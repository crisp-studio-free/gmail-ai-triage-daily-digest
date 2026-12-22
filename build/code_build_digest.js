// ============================================================
//  Build Daily Digest — turn today's TriageLog rows into ONE Slack message
//  Code node, Run Once for All Items, JavaScript
//  Runs after "Read Triage Log".
// ============================================================
const today = $now ? $now.toFormat('yyyy-MM-dd') : new Date().toISOString().slice(0, 10);

const LABELS = {
  urgent: 'Urgent', customer: 'Customer', finance: 'Finance',
  action: 'Action needed', fyi: 'FYI', spam: 'Spam'
};
const PRIORITY = { urgent: 0, customer: 1, finance: 2, action: 3, fyi: 4, spam: 5 };

const rows = $input.all()
  .map((item) => item.json || {})
  .filter((row) => String(row.date || '').trim() === today);

const counts = { urgent: 0, customer: 0, finance: 0, action: 0, fyi: 0, spam: 0 };
let urgentCount = 0;
for (const row of rows) {
  const category = String(row.category || 'fyi').toLowerCase().trim();
  if (counts[category] === undefined) counts[category] = 0;
  counts[category]++;
  if (row.urgent === true || String(row.urgent).toLowerCase() === 'true') urgentCount++;
}

const breakdown = Object.keys(counts)
  .filter((k) => counts[k] > 0)
  .map((k) => (LABELS[k] || k) + ': ' + counts[k])
  .join(' · ');

const lines = [];
lines.push('☀️ *Inbox digest — ' + today + '*');
lines.push('*' + rows.length + '* email' + (rows.length === 1 ? '' : 's') + ' triaged · *' + urgentCount + '* urgent');
if (breakdown) lines.push(breakdown);

const top = rows
  .slice()
  .sort((a, b) => {
    const pa = PRIORITY[String(a.category || '').toLowerCase()] ?? 9;
    const pb = PRIORITY[String(b.category || '').toLowerCase()] ?? 9;
    if (pa !== pb) return pa - pb;
    return String(b.received_at || '').localeCompare(String(a.received_at || ''));
  })
  .slice(0, 8);

const safe = (value) => String(value === undefined || value === null ? '' : value)
  .replace(/[<>]/g, ' ')
  .replace(/\s+/g, ' ')
  .trim();

if (top.length) {
  lines.push('');
  for (const row of top) {
    const category = String(row.category || 'fyi').toLowerCase();
    const tag = LABELS[category] || row.category || 'FYI';
    const who = safe(row.from_name || row.from_email || 'unknown');
    lines.push('• *' + tag + '* — ' + (safe(row.summary || row.subject) || '(no summary)') + ' (' + who + ')');
  }
  if (rows.length > top.length) {
    lines.push('…and ' + (rows.length - top.length) + ' more in the TriageLog sheet.');
  }
}

return [{ json: { digestText: lines.join('\n'), date: today, total: rows.length, urgent: urgentCount } }];
