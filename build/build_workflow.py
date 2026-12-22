#!/usr/bin/env python3
"""Builds workflow/gmail-ai-triage-daily-digest.json for Automation Workflows.

The n8n workflow JSON is assembled here so node ids are stable and the three
Code node scripts stay in separate, readable files (build/code_*.js).
Run from anywhere:  python3 build/build_workflow.py
"""
import json
import pathlib
import uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
OUT = ROOT / "workflow" / "gmail-ai-triage-daily-digest.json"

NS = uuid.UUID("21e2d9a8-6f19-4a5b-9a3d-6c0b6d8f0a11")


def nid(name: str) -> str:
    return str(uuid.uuid5(NS, name))


def read_code(filename: str) -> str:
    return (BUILD / filename).read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Code nodes
# ---------------------------------------------------------------------------
prepare_code = read_code("code_prepare_email.js")
parse_code = read_code("code_parse_ai_result.js")
digest_code = read_code("code_build_digest.js")

# ---------------------------------------------------------------------------
# Sheet schema — must match the TriageLog header row exactly, in this order
# ---------------------------------------------------------------------------
SHEET_COLUMNS = [
    ("received_at", "string"),
    ("date", "string"),
    ("category", "string"),
    ("urgent", "boolean"),
    ("from_email", "string"),
    ("from_name", "string"),
    ("subject", "string"),
    ("summary", "string"),
    ("action", "string"),
    ("confidence", "number"),
    ("email_id", "string"),
    ("thread_id", "string"),
    ("gmail_link", "string"),
    ("processed_at", "string"),
]


def sheet_schema():
    return [
        {
            "id": col,
            "displayName": col,
            "required": False,
            "defaultMatch": False,
            "display": True,
            "type": typ,
            "canBeUsedToMatch": True,
        }
        for col, typ in SHEET_COLUMNS
    ]


def sheet_value():
    return {col: "={{ $json.%s }}" % col for col, _ in SHEET_COLUMNS}


# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------
nodes = []


def node(name, type_, type_version, position, parameters, **extra):
    n = {
        "parameters": parameters,
        "id": nid(name),
        "name": name,
        "type": type_,
        "typeVersion": type_version,
        "position": list(position),
    }
    n.update(extra)
    nodes.append(n)
    return n


def sticky(name, position, width, height, content, color=4):
    return node(
        name,
        "n8n-nodes-base.stickyNote",
        1,
        position,
        {"content": content, "height": height, "width": width, "color": color},
    )


# --- Triggers ---------------------------------------------------------------
node(
    "Gmail Trigger",
    "n8n-nodes-base.gmailTrigger",
    1.2,
    [0, -40],
    {
        "pollTimes": {"item": [{"mode": "everyMinute"}]},
        "simple": False,
        "filters": {"q": "-from:me -in:chat -category:promotions -category:social"},
        "options": {},
    },
)

node(
    "Daily Digest (08:00)",
    "n8n-nodes-base.scheduleTrigger",
    1.2,
    [0, 480],
    {
        "rule": {
            "interval": [
                {"field": "days", "triggerAtHour": 8, "triggerAtMinute": 0}
            ]
        }
    },
)

# --- Config -----------------------------------------------------------------
node(
    "Config",
    "n8n-nodes-base.set",
    3.4,
    [280, 220],
    {
        "assignments": {
            "assignments": [
                {
                    "id": nid("cfg-aiBaseUrl"),
                    "name": "aiBaseUrl",
                    "value": "https://api.openai.com/v1",
                    "type": "string",
                },
                {
                    "id": nid("cfg-aiModel"),
                    "name": "aiModel",
                    "value": "gpt-4o-mini",
                    "type": "string",
                },
                {
                    "id": nid("cfg-sheetId"),
                    "name": "sheetId",
                    "value": "REPLACE_WITH_YOUR_SPREADSHEET_ID",
                    "type": "string",
                },
                {
                    "id": nid("cfg-logSheetName"),
                    "name": "logSheetName",
                    "value": "TriageLog",
                    "type": "string",
                },
                {
                    "id": nid("cfg-urgentChannel"),
                    "name": "urgentChannel",
                    "value": "#inbox-urgent",
                    "type": "string",
                },
                {
                    "id": nid("cfg-digestChannel"),
                    "name": "digestChannel",
                    "value": "#inbox-digest",
                    "type": "string",
                },
            ]
        },
        "includeOtherFields": True,
        "options": {},
    },
)

# --- Branch: is this a new email or the daily schedule? ----------------------
node(
    "Is a new email?",
    "n8n-nodes-base.if",
    2.2,
    [560, 220],
    {
        "conditions": {
            "options": {
                "caseSensitive": True,
                "leftValue": "",
                "typeValidation": "strict",
                "version": 2,
            },
            "conditions": [
                {
                    "id": nid("cond-is-email"),
                    "leftValue": "={{ Boolean($json.threadId) }}",
                    "rightValue": "",
                    "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                }
            ],
            "combinator": "and",
        },
        "options": {},
    },
)

# --- Email branch -------------------------------------------------------------
node(
    "Prepare Email",
    "n8n-nodes-base.code",
    2,
    [840, -40],
    {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": prepare_code},
)

node(
    "AI Triage",
    "n8n-nodes-base.httpRequest",
    4.2,
    [1120, -40],
    {
        "method": "POST",
        "url": "={{ $json.aiBaseUrl.endsWith('/') ? $json.aiBaseUrl.slice(0, -1) : $json.aiBaseUrl }}/chat/completions",
        "authentication": "genericCredentialType",
        "genericAuthType": "httpHeaderAuth",
        "sendHeaders": True,
        "headerParameters": {
            "parameters": [{"name": "Content-Type", "value": "application/json"}]
        },
        "sendBody": True,
        "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ model: $json.aiModel, temperature: 0, response_format: { type: 'json_object' }, messages: [ { role: 'system', content: $json.systemPrompt }, { role: 'user', content: $json.userPrompt } ] }) }}",
        "options": {"timeout": 60000},
    },
    onError="continueRegularOutput",
    retryOnFail=True,
    maxTries=2,
    waitBetweenTries=3000,
)

node(
    "Parse AI Result",
    "n8n-nodes-base.code",
    2,
    [1400, -40],
    {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": parse_code},
)

node(
    "Log to TriageLog",
    "n8n-nodes-base.googleSheets",
    4.5,
    [1680, -40],
    {
        "operation": "append",
        "documentId": {
            "__rl": True,
            "value": "={{ $('Config').first().json.sheetId }}",
            "mode": "id",
        },
        "sheetName": {
            "__rl": True,
            "value": "={{ $('Config').first().json.logSheetName }}",
            "mode": "name",
        },
        "columns": {
            "mappingMode": "defineBelow",
            "value": sheet_value(),
            "matchingColumns": [],
            "schema": sheet_schema(),
        },
        "options": {},
    },
)

node(
    "Urgent?",    "n8n-nodes-base.if",
    2.2,
    [1960, -40],
    {
        "conditions": {
            "options": {
                "caseSensitive": True,
                "leftValue": "",
                "typeValidation": "strict",
                "version": 2,
            },
            "conditions": [
                {
                    "id": nid("cond-urgent"),
                    "leftValue": "={{ $json.urgent === true || String($json.urgent).toLowerCase() === 'true' }}",
                    "rightValue": "",
                    "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                }
            ],
            "combinator": "and",
        },
        "options": {},
    },
)

node(
    "Slack: Urgent Alert",
    "n8n-nodes-base.slack",
    2.4,
    [2240, -40],
    {
        "resource": "message",
        "operation": "post",
        "select": "channel",
        "channelId": {
            "__rl": True,
            "value": "={{ $('Config').first().json.urgentChannel }}",
            "mode": "name",
        },
        "messageType": "text",
        "text": "=🚨 *Urgent email* ({{ $json.category }})\n*From:* {{ $json.from_name }} <{{ $json.from_email }}>\n*Subject:* {{ $json.subject }}\n*Summary:* {{ $json.summary }}\n*Action:* {{ $json.action }}\n<{{ $json.gmail_link }}|Open in Gmail>",
        "otherOptions": {},
    },
)

# --- Daily digest branch -------------------------------------------------------
node(
    "Read Triage Log",
    "n8n-nodes-base.googleSheets",
    4.5,
    [840, 480],
    {
        "operation": "read",
        "documentId": {
            "__rl": True,
            "value": "={{ $('Config').first().json.sheetId }}",
            "mode": "id",
        },
        "sheetName": {
            "__rl": True,
            "value": "={{ $('Config').first().json.logSheetName }}",
            "mode": "name",
        },
        "options": {},
    },
)

node(
    "Build Daily Digest",
    "n8n-nodes-base.code",
    2,
    [1120, 480],
    {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": digest_code},
)

node(
    "Slack: Daily Digest",
    "n8n-nodes-base.slack",
    2.4,
    [1400, 480],
    {
        "resource": "message",
        "operation": "post",
        "select": "channel",
        "channelId": {
            "__rl": True,
            "value": "={{ $('Config').first().json.digestChannel }}",
            "mode": "name",
        },
        "messageType": "text",
        "text": "={{ $json.digestText }}",
        "otherOptions": {},
    },
)

# --- Sticky notes ---------------------------------------------------------------
sticky(
    "Note: Overview",
    [-560, -420],
    1120,
    270,
    "## Gmail AI Triage + Daily Slack Digest\n"
    "**Flow:** every new Gmail message is classified by AI into one of six categories "
    "(urgent / customer / finance / action / fyi / spam), logged to Google Sheets, sent to Slack right away when it is urgent, "
    "and summarised in one daily 08:00 digest.\n\n"
    "**Read-only Gmail:** the workflow never sends, deletes, archives or labels email.\n"
    "**Setup:** fill in the **Config** node, connect 4 credentials (Gmail OAuth2, Google Sheets OAuth2, Slack, HTTP Header Auth for your AI key), "
    "create the *TriageLog* tab with the 14 headers listed in the setup guide, then test once and activate.",
    color=4,
)

sticky(
    "Note: Config",
    [280, -380],
    760,
    270,
    "### ⚙️ Config — edit these 6 values\n"
    "- **sheetId**: the ID in your Sheet URL (`docs.google.com/spreadsheets/d/<ID>/edit`)\n"
    "- **logSheetName**: tab name, default `TriageLog`\n"
    "- **urgentChannel** / **digestChannel**: Slack channel names (e.g. `#inbox-urgent`, `#inbox-digest`) — the bot must be invited to both\n"
    "- **aiBaseUrl** / **aiModel**: default OpenAI `https://api.openai.com/v1` + `gpt-4o-mini`. "
    "Groq: `https://api.groq.com/openai/v1` + `llama-3.3-70b-versatile`",
    color=5,
)

sticky(
    "Note: AI credential",
    [1120, -420],
    820,
    300,
    "### AI Triage — HTTP Header Auth\n"
    "Create an **HTTP Header Auth** credential for the AI call:\n"
    "- Name: `Authorization`\n"
    "- Value: `Bearer sk-...` (your OpenAI-compatible API key)\n\n"
    "Works with any OpenAI-compatible `/chat/completions` endpoint: OpenAI, Groq, OpenRouter, a local LLM.\n"
    "If the call fails, the node continues and Parse AI Result logs the email as **fyi** with *Review manually* — no email is lost.",
    color=6,
)

sticky(
    "Note: Read-only Gmail",
    [1960, 240],
    660,
    220,
    "### Safety notes\n"
    "- Gmail is **read-only** — nothing is ever sent, deleted, archived or labelled.\n"
    "- Urgent alerts and the 08:00 digest are Slack messages only.\n"
    "- Re-running the daily digest reads today's rows from *TriageLog*; nothing is modified.",
    color=3,
)

# ---------------------------------------------------------------------------
# Connections
# ---------------------------------------------------------------------------
def main(dst: str, idx: int = 0):
    return {"node": dst, "type": "main", "index": idx}


connections = {
    "Gmail Trigger": {"main": [[main("Config")]]},
    "Daily Digest (08:00)": {"main": [[main("Config")]]},
    "Config": {"main": [[main("Is a new email?")]]},
    "Is a new email?": {"main": [[main("Prepare Email")], [main("Read Triage Log")]]},
    "Prepare Email": {"main": [[main("AI Triage")]]},
    "AI Triage": {"main": [[main("Parse AI Result")]]},
    "Parse AI Result": {"main": [[main("Log to TriageLog")]]},
    "Log to TriageLog": {"main": [[main("Urgent?")]]},
    "Urgent?": {"main": [[main("Slack: Urgent Alert")], []]},
    "Read Triage Log": {"main": [[main("Build Daily Digest")]]},
    "Build Daily Digest": {"main": [[main("Slack: Daily Digest")]]},
}

workflow = {
    "name": "Gmail AI Triage + Daily Slack Digest",
    "nodes": nodes,
    "pinData": {},
    "connections": connections,
    "active": False,
    "settings": {"executionOrder": "v1"},
    "versionId": "7d3f0c4e-2b67-4a58-9f3e-58b2f1f2b0c1",
    "meta": {"templateCredsSetupCompleted": False},
    "tags": [],
}

OUT.write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"wrote {OUT} — {len(nodes)} nodes, {len(connections)} connection entries")
