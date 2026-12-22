#!/usr/bin/env python3
"""Builds build/harness_workflow.json — a test-only n8n workflow that runs the
three REAL Code node scripts (Prepare Email, Parse AI Result, Build Daily Digest)
inside a real n8n runtime with mocked Gmail / AI / Google Sheets data.

Run:  python3 build/make_harness.py
Then: n8n import:workflow --input=build/harness_workflow.json  &&  n8n execute --id=<id>
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"

prepare_code = (BUILD / "code_prepare_email.js").read_text(encoding="utf-8")
parse_code = (BUILD / "code_parse_ai_result.js").read_text(encoding="utf-8")
digest_code = (BUILD / "code_build_digest.js").read_text(encoding="utf-8")

# Use the REAL Config node from the shipped workflow in the harness so the exact
# Set node parameters (assignments + includeOtherFields) are exercised too.
workflow_json = json.loads((ROOT / "workflow" / "gmail-ai-triage-daily-digest.json").read_text(encoding="utf-8"))
config_node = next(n for n in workflow_json["nodes"] if n["name"] == "Config")
config_node["position"] = [300, 0]

mock_emails = r"""
// Harness mock — Gmail Trigger (Simplify = OFF) output (no Config fields yet).
// Dates are relative to $now so "today" always matches the digest run.
const iso = (minsAgo) => $now.minus({ minutes: minsAgo }).toISO();

const emails = [
  {
    id: 'm-001', threadId: 't-001', date: iso(45), snippet: 'Our card on file was declined and the portal says the account is suspended today...',
    from: { text: 'Mina Park <mina@acme-customer.com>', value: [{ address: 'mina@acme-customer.com', name: 'Mina Park' }] },
    to: { text: 'owner@smallbiz.com' },
    subject: 'URGENT: Payment failed on invoice #2291 - service suspended today',
    text: 'Hi, our card on file was declined and the portal says the account is suspended today. We have a shipment going out this afternoon. Can you take a new card over the phone before noon?',
    headers: { from: 'Mina Park <mina@acme-customer.com>', subject: 'URGENT: Payment failed on invoice #2291 - service suspended today' },
  },
  {
    id: 'm-002', threadId: 't-002', date: iso(120), snippet: 'Does the linen shirt come in size M?',
    from: { text: 'Daniel Cho <daniel@prospect.io>', value: [{ address: 'daniel@prospect.io', name: 'Daniel Cho' }] },
    to: { text: 'owner@smallbiz.com' },
    subject: 'Quick question about the linen shirt',
    html: '<div><p>Hi!</p><p>Does the <b>linen shirt</b> come in size M, and what is the price with shipping to Busan?</p><p>Thanks,<br>Daniel</p></div>',
    snippet: 'Does the linen shirt come in size M?',
    headers: { from: 'Daniel Cho <daniel@prospect.io>' },
  },
  {
    id: 'm-003', threadId: 't-003', date: iso(180), snippet: 'Your receipt from Acme Billing #1042-7731',
    from: { text: 'Acme Billing <billing@acme-billing.com>', value: [{ address: 'billing@acme-billing.com', name: 'Acme Billing' }] },
    to: { text: 'owner@smallbiz.com' },
    subject: 'Your receipt from Acme Billing #1042-7731',
    text: 'Receipt for your subscription: Pro Plan, $49.00, paid on the 2nd. Invoice #1042-7731. This is an automated message.',
    snippet: 'Receipt for your subscription: Pro Plan, $49.00',
  },
  {
    id: 'm-004', threadId: 't-004', date: iso(300), snippet: 'Partnership agreement for signature - please review by Dec 30',
    from: { text: 'Grace Lim <grace@partnerstudio.co>', value: [{ address: 'grace@partnerstudio.co', name: 'Grace Lim' }] },
    to: { text: 'owner@smallbiz.com' },
    subject: 'Partnership agreement for signature - please review by Dec 30',
    text: 'Attached is the partnership agreement we discussed. It needs your signature before December 30 so we can start in January. No rush today, but please read it this week.',
    snippet: 'Attached is the partnership agreement we discussed.',
  },
  {
    id: 'm-005', threadId: 't-005', date: iso(400), snippet: 'Scheduled maintenance notice for your workspace',
    from: { text: 'Workspace Status <no-reply@status.tools.com>', value: [{ address: 'no-reply@status.tools.com', name: 'Workspace Status' }] },
    to: { text: 'owner@smallbiz.com' },
    subject: 'Scheduled maintenance notice for your workspace',
    text: 'The workspace will undergo scheduled maintenance on Sunday 02:00-03:00 UTC. No action is required on your part.',
    snippet: 'No action is required on your part.',
  },
  {
    id: 'm-006', threadId: 't-006', date: iso(360), snippet: 'Grow your Instagram by 10x this month - limited spots',
    from: { text: 'Growth Team <sales@growfast.biz>', value: [{ address: 'sales@growfast.biz', name: 'Growth Team' }] },
    to: { text: 'owner@smallbiz.com' },
    subject: 'Grow your Instagram by 10x this month - limited spots',
    text: 'Hi there, we can get you 10,000 real followers in 30 days. Reply YES to claim a limited spot, offer ends tonight!',
    snippet: 'Grow your Instagram by 10x this month',
  },
];

return emails.map((e) => ({ json: e }));
"""

mock_ai = r"""
// Harness mock — OpenAI-compatible /chat/completions responses, same order as the emails.
const responses = [
  { choices: [{ message: { content: '{"category":"urgent","urgent":true,"summary":"Card declined and the portal is suspended today; the shipment goes out this afternoon.","action":"Call Mina and take a new card before noon","confidence":0.96}' } }] },
  { choices: [{ message: { content: '```json\n{"category":"customer","urgent":false,"summary":"Prospect asks whether the linen shirt comes in size M and the price with shipping.","action":"Reply with size availability and price","confidence":0.9}\n```' } }] },
  { choices: [{ message: { content: '{"category":"finance","urgent":false,"summary":"Acme Billing receipt for the Pro Plan subscription at 49 dollars.","action":"File the receipt and log the expense","confidence":0.88}' } }] },
  { choices: [{ message: { content: '{"category":"action","urgent":false,"summary":"Partnership agreement needs a signature before December 30.","action":"Read and sign the agreement this week","confidence":0.85}' } }] },
  { choices: [{ message: { content: 'this is not json at all' } }] },
  { choices: [{ message: { content: '{"category":"spam","urgent":false,"summary":"Cold outreach promising 10,000 Instagram followers in 30 days.","action":"None","confidence":0.97}' } }] },
];
return responses.map((r) => ({ json: r }));
"""

mock_rows = r"""
// Harness mock — what "Read Triage Log" returns for the Google Sheet (column names = keys).
// Adds one row from yesterday and one intentional junk row to prove the date filter works.
const rows = $input.all().map((item) => {
  const r = item.json;
  return { json: {
    received_at: r.received_at, date: r.date, category: r.category, urgent: r.urgent,
    from_email: r.from_email, from_name: r.from_name, subject: r.subject,
    summary: r.summary, action: r.action, confidence: r.confidence,
    email_id: r.email_id, thread_id: r.thread_id, gmail_link: r.gmail_link,
    processed_at: r.processed_at,
  } };
});
rows.unshift({ json: {
  received_at: $now.minus({ days: 1 }).toISO(), date: $now.minus({ days: 1 }).toFormat('yyyy-MM-dd'),
  category: 'urgent', urgent: true, from_email: 'old@example.com', from_name: 'Yesterday Sender',
  subject: 'Yesterday urgent email (must be excluded)', summary: 'Row from yesterday - must not appear in today\'s digest.',
  action: 'None', confidence: 0.9, email_id: 'old-1', thread_id: 'old-t', gmail_link: 'https://example.com', processed_at: $now.minus({ days: 1 }).toISO(),
} });
return rows;
"""


def code_node(name, code, pos):
    return {
        "parameters": {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": code},
        "id": "harness-" + name.lower().replace(" ", "-"),
        "name": name,
        "type": "n8n-nodes-base.code",
        "typeVersion": 2,
        "position": pos,
    }


nodes = [
    {
        "parameters": {},
        "id": "harness-manual",
        "name": "Manual Trigger",
        "type": "n8n-nodes-base.manualTrigger",
        "typeVersion": 1,
        "position": [0, 0],
    },
    code_node("Mock Emails", mock_emails, [200, 0]),
    config_node,
    code_node("Prepare Email", prepare_code, [400, 0]),
    code_node("Mock AI Responses", mock_ai, [600, 0]),
    code_node("Parse AI Result", parse_code, [800, 0]),
    code_node("Mock Sheet Rows", mock_rows, [1000, 0]),
    code_node("Build Daily Digest", digest_code, [1200, 0]),
    {
        "parameters": {},
        "id": "harness-noop",
        "name": "End",
        "type": "n8n-nodes-base.noOp",
        "typeVersion": 1,
        "position": [1400, 0],
    },
]

order = [n["name"] for n in nodes]
connections = {}
for a, b in zip(order, order[1:]):
    connections[a] = {"main": [[{"node": b, "type": "main", "index": 0}]]}

workflow = {
    "name": "HARNESS - Gmail AI Triage + Daily Slack Digest",
    "nodes": nodes,
    "pinData": {},
    "connections": connections,
    "active": False,
    "settings": {"executionOrder": "v1", "timezone": "Asia/Seoul"},
    "versionId": "harness-0000-0000-0000-000000000001",
    "meta": {},
    "tags": [],
}

out = BUILD / "harness_workflow.json"
out.write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("wrote", out)
