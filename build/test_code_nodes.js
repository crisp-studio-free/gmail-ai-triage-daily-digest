#!/usr/bin/env node
/**
 * test_code_nodes.js — offline unit tests for the three n8n Code node scripts.
 * No n8n needed: a tiny mock supplies the n8n globals ($input, $(), $now).
 *
 *   node build/test_code_nodes.js
 *
 * Exits 0 on success and prints a short summary. Also rewrites
 * samples/sample-sheet-rows.csv and samples/sample-digest.txt so the docs
 * always match the code.
 */
'use strict';
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const read = (p) => fs.readFileSync(path.join(ROOT, p), 'utf8');

const prepareSrc = read('build/code_prepare_email.js');
const parseSrc = read('build/code_parse_ai_result.js');
const digestSrc = read('build/code_build_digest.js');
const sampleEmails = JSON.parse(read('samples/sample-emails.json'));
const sampleAi = JSON.parse(read('samples/sample-ai-responses.json'));

// ---------------------------------------------------------------------------
// n8n runtime mocks
// ---------------------------------------------------------------------------
function makeNow(date, zone = 'Asia/Seoul') {
  return {
    zoneName: zone,
    toISO: () => date.toISOString(),
    toFormat: (fmt) => {
      if (fmt === 'yyyy-MM-dd') {
        return new Intl.DateTimeFormat('en-CA', { timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit' }).format(date);
      }
      return date.toISOString();
    },
    minus: ({ days = 0, hours = 0, minutes = 0 }) =>
      makeNow(new Date(date.getTime() - ((days * 24 + hours) * 60 + minutes) * 60000), zone),
  };
}

const FIXED_NOW = makeNow(new Date('2026-12-23T05:00:00.000Z')); // 14:00 KST, 23 Dec 2026

function compile(src) {
  return new Function('$input', '$now', '$', src);
}

function runCode(src, items, { named = {}, now = FIXED_NOW } = {}) {
  const fn = compile(src);
  const $input = { all: () => items };
  const $ = (name) => {
    if (!(name in named)) throw new Error('node not found: ' + name);
    return { all: () => named[name], first: () => named[name][0], item: named[name][0] };
  };
  return fn($input, now, $);
}

// ---------------------------------------------------------------------------
// Assertions
// ---------------------------------------------------------------------------
let passed = 0;
const failures = [];
function ok(cond, msg) {
  if (cond) passed++;
  else failures.push(msg);
}
function eq(actual, expected, msg) {
  const a = JSON.stringify(actual), e = JSON.stringify(expected);
  if (a === e) passed++;
  else failures.push(`${msg} — expected ${e}, got ${a}`);
}

// ---------------------------------------------------------------------------
// 1. Prepare Email
// ---------------------------------------------------------------------------
const CONFIG = {
  aiBaseUrl: 'https://api.openai.com/v1',
  aiModel: 'gpt-4o-mini',
  sheetId: 'SHEET_ID_EXAMPLE',
  logSheetName: 'TriageLog',
  urgentChannel: '#inbox-urgent',
  digestChannel: '#inbox-digest',
};

const gmailItems = sampleEmails.map((e) => ({ json: Object.assign({}, CONFIG, e) }));
const prepared = runCode(prepareSrc, gmailItems);
const p0 = prepared[0].json;
const p1 = prepared[1].json;

eq(prepared.length, 6, 'Prepare: item count');
eq(p0.fromName, 'Mina Park', 'Prepare: fromName (mailparser object)');
eq(p0.fromEmail, 'mina@acme-customer.com', 'Prepare: fromEmail lowercase');
eq(p0.date, '2026-12-23', 'Prepare: localDate in workflow timezone (Asia/Seoul)');
eq(p0.gmailUrl, 'https://mail.google.com/mail/u/0/#all/18f3a1c2d4e50001', 'Prepare: gmail deep link');
eq(p0.aiModel, 'gpt-4o-mini', 'Prepare: config fields copied forward');
ok(p0.userPrompt.includes('Subject: URGENT: Payment failed'), 'Prepare: userPrompt has subject');
ok(p0.systemPrompt.includes('"category":"urgent|customer|finance|action|fyi|spam"'), 'Prepare: system prompt schema');
ok(!p1.body.includes('<'), 'Prepare: html-only body is stripped');
ok(p1.body.includes('linen shirt come in size M'), 'Prepare: html text kept');
eq(p1.subject, 'Quick question about the linen shirt', 'Prepare: subject');

// simple-mode (string From), missing subject, invalid date
const simple = runCode(prepareSrc, [
  { json: Object.assign({}, CONFIG, { id: 'x1', threadId: 't1', From: '"Bob" <BOB@Example.com>', Subject: '', date: 'not-a-date', text: 'hello' }) },
]);
eq(simple[0].json.fromEmail, 'bob@example.com', 'Prepare: simple-mode From string parsed');
eq(simple[0].json.fromName, 'Bob', 'Prepare: simple-mode name parsed');
eq(simple[0].json.subject, '(no subject)', 'Prepare: empty subject fallback');
eq(simple[0].json.date, '2026-12-23', 'Prepare: invalid date falls back to $now');

// internalDate (ms string) and a very long body
const longBody = 'A'.repeat(5000);
const longOne = runCode(prepareSrc, [
  { json: Object.assign({}, CONFIG, { id: 'x2', threadId: 't2', internalDate: String(Date.parse('2026-12-22T16:00:00Z')), subject: 'Long', text: longBody }) },
]);
ok(longOne[0].json.body.length <= 4020 && longOne[0].json.body.endsWith('[truncated]'), 'Prepare: body truncated at 4000 chars');
eq(longOne[0].json.date, '2026-12-23', 'Prepare: internalDate before midnight UTC is 23rd in KST');

// ---------------------------------------------------------------------------
// 2. Parse AI Result
// ---------------------------------------------------------------------------
const responses = sampleAi.map((r) => ({ json: r }));
const parsed = runCode(parseSrc, responses, { named: { 'Prepare Email': prepared } });
const r0 = parsed[0].json;
const r4 = parsed[4].json;

eq(parsed.length, 6, 'Parse: item count');
eq(r0.category, 'urgent', 'Parse: urgent category');
eq(r0.urgent, true, 'Parse: urgent flag true');
eq(r0.confidence, 0.96, 'Parse: confidence kept');
eq(parsed[1].json.category, 'customer', 'Parse: ```json fenced response parsed');
eq(r4.ai_failed, true, 'Parse: invalid JSON flagged as ai_failed');
eq(r4.category, 'fyi', 'Parse: fallback category fyi');
eq(r4.action, 'Review manually', 'Parse: fallback action');
eq(r4.confidence, 0, 'Parse: fallback confidence 0');
eq(parsed[5].json.category, 'spam', 'Parse: spam category');
eq(parsed[0].json.date, '2026-12-23', 'Parse: date carried to row');

// edge cases
const edge = runCode(parseSrc, [
  { json: { choices: [{ message: { content: '{"category":"URGENT","urgent":false,"summary":"x","action":"y","confidence":4}' } }] } },
  { json: { choices: [{ message: { content: '{"category":"unknown-type","urgent":true,"summary":"<b>bold</b>","action":"","confidence":-3}' } }] } },
  { json: { error: 'timeout' } },
  { json: {} },
], { named: { 'Prepare Email': prepared } });
eq(edge[0].json.category, 'urgent', 'Parse: uppercase category normalised');
eq(edge[0].json.urgent, true, 'Parse: category urgent forces urgent flag');
eq(edge[0].json.confidence, 1, 'Parse: confidence clamped to 1');
eq(edge[1].json.category, 'fyi', 'Parse: unknown category becomes fyi');
eq(edge[1].json.urgent, true, 'Parse: explicit urgent:true kept');
ok(!edge[1].json.summary.includes('<'), 'Parse: angle brackets removed from summary');
eq(edge[1].json.action, 'None', 'Parse: empty action becomes None');
eq(edge[1].json.confidence, 0, 'Parse: negative confidence clamped to 0');
eq(edge[2].json.ai_failed, true, 'Parse: API error item falls back');
eq(edge[3].json.ai_failed, true, 'Parse: empty response falls back');

// ---------------------------------------------------------------------------
// 3. Build Daily Digest
// ---------------------------------------------------------------------------
const sheetRows = parsed.map((item) => {
  const r = item.json;
  return {
    json: {
      received_at: r.received_at, date: r.date, category: r.category, urgent: r.urgent,
      from_email: r.from_email, from_name: r.from_name, subject: r.subject,
      summary: r.summary, action: r.action, confidence: r.confidence,
      email_id: r.email_id, thread_id: r.thread_id, gmail_link: r.gmail_link,
      processed_at: r.processed_at,
    },
  };
});
const yesterday = {
  json: {
    received_at: '2026-12-22T03:00:00.000Z', date: '2026-12-22', category: 'urgent', urgent: true,
    from_email: 'old@example.com', from_name: 'Yesterday Sender', subject: 'Old urgent',
    summary: 'Row from yesterday - must not appear.', action: 'None', confidence: 0.9,
    email_id: 'old-1', thread_id: 'old-t', gmail_link: 'https://example.com', processed_at: '2026-12-22T03:00:01.000Z',
  },
};

const digest = runCode(digestSrc, [yesterday, ...sheetRows]);
const d0 = digest[0].json;
eq(d0.total, 6, 'Digest: only today\'s rows counted');
eq(d0.urgent, 1, 'Digest: urgent count');
eq(d0.date, '2026-12-23', 'Digest: digest date');
ok(d0.digestText.includes('*Inbox digest — 2026-12-23*'), 'Digest: header');
ok(d0.digestText.includes('*6* emails triaged · *1* urgent'), 'Digest: totals line');
ok(d0.digestText.includes('Urgent: 1 · Customer: 1 · Finance: 1 · Action needed: 1 · FYI: 1 · Spam: 1'), 'Digest: breakdown line');
ok(!d0.digestText.includes('Yesterday Sender'), 'Digest: yesterday row excluded');
ok(d0.digestText.indexOf('*Urgent*') < d0.digestText.indexOf('*Customer*'), 'Digest: urgent rows listed first');

// > 8 rows → "…and N more"
const many = [];
for (let i = 0; i < 10; i++) {
  many.push({ json: Object.assign({}, sheetRows[1].json, { summary: 'Item ' + i, category: i === 0 ? 'urgent' : 'fyi', urgent: i === 0 }) });
}
const manyDigest = runCode(digestSrc, many)[0].json;
eq(manyDigest.total, 10, 'Digest: 10 rows counted');
ok(manyDigest.digestText.includes('…and 2 more in the TriageLog sheet.'), 'Digest: overflow line');

// string "TRUE" urgent and empty input
const strUrgent = runCode(digestSrc, [
  { json: Object.assign({}, sheetRows[0].json, { urgent: 'TRUE' }) },
])[0].json;
eq(strUrgent.urgent, 1, 'Digest: urgent as string TRUE counted');
const empty = runCode(digestSrc, [])[0].json;
eq(empty.total, 0, 'Digest: empty input total 0');
ok(empty.digestText.includes('*0* emails triaged'), 'Digest: empty digest text');

// ---------------------------------------------------------------------------
// Write sample outputs
// ---------------------------------------------------------------------------
function csvCell(v) {
  const s = String(v === undefined || v === null ? '' : v);
  return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}
const cols = ['received_at', 'date', 'category', 'urgent', 'from_email', 'from_name', 'subject', 'summary', 'action', 'confidence', 'email_id', 'thread_id', 'gmail_link', 'processed_at'];
const csv = [cols.join(',')].concat(sheetRows.map((r) => cols.map((c) => csvCell(r.json[c])).join(','))).join('\n') + '\n';
fs.writeFileSync(path.join(ROOT, 'samples', 'sample-sheet-rows.csv'), csv, 'utf8');
fs.writeFileSync(path.join(ROOT, 'samples', 'sample-digest.txt'), d0.digestText + '\n', 'utf8');

// ---------------------------------------------------------------------------
// Report
// ---------------------------------------------------------------------------
console.log(`assertions passed: ${passed}`);
if (failures.length) {
  console.error(`✗ FAIL — ${failures.length} assertion(s):`);
  for (const f of failures) console.error('  - ' + f);
  process.exit(1);
}
console.log('✓ PASS — all Code node assertions passed; samples/sample-sheet-rows.csv and samples/sample-digest.txt rewritten');
