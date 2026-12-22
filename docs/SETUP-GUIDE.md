# Gmail AI Triage + Daily Slack Digest — Setup Guide

**Time needed:** 10–15 minutes · **n8n version:** 1.x (tested on 1.123.111)

This guide takes you from the downloaded JSON to a working, active workflow. Follow it in order.

---

## 0. What you need

| # | Item | Where it is used |
| --- | --- | --- |
| 1 | n8n 1.x (Cloud or self-hosted) | runs the workflow |
| 2 | Gmail account | Gmail Trigger (OAuth2) |
| 3 | Google account + one Google Sheet | Log to TriageLog / Read Triage Log (Google Sheets OAuth2) |
| 4 | Slack workspace | Slack: Urgent Alert / Slack: Daily Digest (Slack API) |
| 5 | OpenAI-compatible API key (OpenAI, Groq, OpenRouter, …) | AI Triage (HTTP Header Auth) |

You do **not** change any code to get started. All settings live in the **Config** node.

---

## 1. Create the TriageLog sheet

1. Create a new Google Sheet (any name).
2. Rename the first tab to exactly **`TriageLog`** (uppercase T, uppercase L, no spaces).
3. Put these 14 headers in **row 1, columns A–N, in this exact order** (lowercase, underscores only):

   `received_at`, `date`, `category`, `urgent`, `from_email`, `from_name`, `subject`, `summary`, `action`, `confidence`, `email_id`, `thread_id`, `gmail_link`, `processed_at`

   Copy-paste this one-liner into cell A1 (tab-separated, lands in 14 columns):

   ```
   received_at	date	category	urgent	from_email	from_name	subject	summary	action	confidence	email_id	thread_id	gmail_link	processed_at
   ```

4. Copy the **spreadsheet ID** from the URL:
   `https://docs.google.com/spreadsheets/d/<THIS_LONG_ID>/edit`

> **Why exact names?** n8n's Google Sheets node compares the sheet's header row with the list of
> columns saved in the node. Extra spaces or different capitalisation produce the error
> *"Column names were updated after the node's setup"*. If you see it, re-open the node and re-select
> the sheet, or fix the header names.

| Column | What goes in it |
| --- | --- |
| `received_at` | ISO timestamp of the email (e.g. `2026-12-23T00:30:00.000Z`) |
| `date` | Local date in the workflow timezone (`2026-12-23`) — the digest filters on this |
| `category` | `urgent`, `customer`, `finance`, `action`, `fyi` or `spam` |
| `urgent` | `TRUE` / `FALSE` |
| `from_email` / `from_name` | sender |
| `subject` | email subject |
| `summary` | one-sentence AI summary |
| `action` | suggested next step (or `None`) |
| `confidence` | AI confidence 0–1 |
| `email_id` / `thread_id` | Gmail IDs |
| `gmail_link` | deep link that opens the thread in Gmail |
| `processed_at` | when the workflow ran |

---

## 2. Import the workflow

1. In n8n open **Workflows → … menu → Import from File** (or `Ctrl/Cmd + O`).
2. Choose `workflow/gmail-ai-triage-daily-digest.json`.
3. The canvas shows 13 nodes and 4 sticky notes. The workflow imports **inactive**.

---

## 3. Connect the four credentials

Open each node and pick (or create) a credential of the type below. You only create each credential once.

### 3.1 Gmail OAuth2 — on **Gmail Trigger**

- Create **Gmail OAuth2 API** credential → **Sign in with Google** and approve access.
- n8n's Gmail OAuth2 credential handles the scopes; the workflow only reads messages (no send/delete/label actions are sent).

### 3.2 Google Sheets OAuth2 — on **Log to TriageLog** and **Read Triage Log**

- Create one **Google Sheets OAuth2 API** credential → Sign in with Google.
- Select the same credential on both nodes.

### 3.3 Slack API — on **Slack: Urgent Alert** and **Slack: Daily Digest**

- Create a Slack app at https://api.slack.com/apps → **From scratch**, pick your workspace.
- **OAuth & Permissions → Bot Token Scopes:** `chat:write`, `channels:read`, `groups:read`
  (`channels:read` lets n8n resolve a channel name like `#inbox-urgent`).
- Install the app to the workspace and copy the **Bot User OAuth Token** (`xoxb-…`).
- In n8n create a **Slack API** credential with that token (the node also accepts a **Slack OAuth2 API** credential if you prefer).
- In Slack, **invite the app to both channels**:

  ```
  /invite @your-bot-name
  ```

  (run it in `#inbox-urgent` and `#inbox-digest`).

### 3.4 HTTP Header Auth — on **AI Triage**

- n8n: **Credentials → New → HTTP Header Auth**.
- **Name:** `Authorization`
- **Value:** `Bearer sk-…` (include the word `Bearer` and one space, then your API key)

This one credential works with any OpenAI-compatible API: OpenAI, Groq, OpenRouter, a local LLM.

---

## 4. Fill in the Config node

Double-click **Config** and edit these six fields. Nothing else needs editing to start.

| Field | Default | What to enter |
| --- | --- | --- |
| `aiBaseUrl` | `https://api.openai.com/v1` | OpenAI: keep. Groq: `https://api.groq.com/openai/v1`. OpenRouter: `https://openrouter.ai/api/v1`. No trailing slash needed. |
| `aiModel` | `gpt-4o-mini` | A model that supports JSON mode on your provider, e.g. `gpt-4o-mini`, `gpt-4.1-mini`, `llama-3.3-70b-versatile` (Groq) |
| `sheetId` | `REPLACE_WITH_YOUR_SPREADSHEET_ID` | The ID from step 1 |
| `logSheetName` | `TriageLog` | The tab name from step 1 |
| `urgentChannel` | `#inbox-urgent` | Slack channel **name** for instant urgent alerts (with `#`) |
| `digestChannel` | `#inbox-digest` | Slack channel **name** for the 08:00 digest. Use the same channel as `urgentChannel` if you want one channel only. |

> `Config` also carries the email item through unchanged (*Include Other Input Fields* is on), so
> Gmail messages flow straight to the next node.

---

## 5. Set the workflow timezone

Open **Workflow Settings** (top-right menu → Settings) → **Timezone** → choose your timezone
(e.g. `Asia/Seoul`, `Europe/Berlin`, `America/New_York`).

- The **08:00** schedule and the **`date`** written into each row use this timezone.
- The daily digest only counts rows whose `date` equals today in this timezone.

---

## 6. First test run

1. Click **Execute workflow**.
   - **Gmail Trigger** in manual mode returns your newest message (1 item) and runs the whole triage path.
   - The **Daily Digest (08:00)** branch also runs once in a manual test and reads today's rows.
2. Check the result:
   - **Log to TriageLog** → a new row in `TriageLog` with your newest email's category, summary, action, confidence and Gmail link.
   - **Slack: Urgent Alert** → only if the email was classified `urgent` (if the newest email is not urgent, nothing is posted — that is correct).
   - **Slack: Daily Digest** → one digest message listing the emails triaged today.
3. If a node shows an error, open **Troubleshooting** below before retrying.
4. When the run is clean, toggle **Active** (top-right).

> The 08:00 run does not need the workflow editor to be open: once the workflow is **Active**,
> n8n runs the schedule itself.

---

## 7. What happens on each email

1. **Gmail Trigger** polls once a minute. Default query:
   `-from:me -in:chat -category:promotions -category:social`
   Edit it in the trigger under **Filters → Search Query (`q`)**.
   (`-from:me` avoids your own sent mail; remove the categories if you want promotions triaged too.)
   **Simplify** is set to **OFF** so the full body and headers come through.
2. **Config** adds the six settings.
3. **Is a new email?** sends emails down the triage path (it checks for a Gmail `threadId`).
4. **Prepare Email** builds a normalised email (`fromName`, `fromEmail`, `subject`, `body`, `date`,
   `gmailUrl`) and the AI prompt. HTML-only emails are converted to text. Body is cut at 4,000 chars.
5. **AI Triage** calls `POST {aiBaseUrl}/chat/completions` with `temperature: 0`,
   `response_format: {"type":"json_object"}` and a strict system prompt that asks for:
   `{"category":"…","urgent":true|false,"summary":"…","action":"…","confidence":0.0–1.0}`
6. **Parse AI Result** validates what came back:
   - fenced ` ```json ` blocks are unwrapped
   - an unknown category becomes `fyi`
   - `category: "urgent"` forces `urgent = true`
   - confidence is clamped to 0–1
   - if the HTTP call failed or the reply is not JSON → the email is still logged, as `fyi` with action `Review manually` and confidence `0`
7. **Log to TriageLog** appends the row (14 columns).
8. **Urgent?** → true → **Slack: Urgent Alert** posts:

   ```
   🚨 Urgent email (urgent)
   From: Mina Park <mina@acme-customer.com>
   Subject: URGENT: Payment failed on invoice #2291 - service suspended today
   Summary: Card declined and the portal is suspended today; the shipment goes out this afternoon.
   Action: Call Mina and take a new card before noon
   Open in Gmail
   ```

9. At **08:00** the **Daily Digest** branch reads the whole `TriageLog` tab, keeps today's rows, and posts
   one Slack summary:

   ```
   ☀️ Inbox digest — 2026-12-23
   6 emails triaged · 1 urgent
   Urgent: 1 · Customer: 1 · Finance: 1 · Action needed: 1 · FYI: 1 · Spam: 1

   • Urgent — Card declined and the portal is suspended today… (Mina Park)
   • Customer — Prospect asks whether the linen shirt comes in size M… (Daniel Cho)
   …
   ```

---

## 8. Tuning (optional)

| Want to change | Where |
| --- | --- |
| Categories, wording of the summary / action limits, "urgent" definition | `Prepare Email` Code node → `SYSTEM_PROMPT` (plain text at the top) |
| Which mail is picked up (e.g. include promotions) | `Gmail Trigger` → Filters → `q` |
| Digest time (default 08:00) | `Daily Digest (08:00)` → Trigger Rules → hour / minute |
| Slack channel names | `Config` → `urgentChannel`, `digestChannel` |
| AI provider / model | `Config` → `aiBaseUrl`, `aiModel` (and the HTTP Header Auth credential if the key changes) |
| Body length sent to the model | `Prepare Email` → `MAX_BODY_CHARS` (default `4000`) |
| Digest list length (default 8 rows) | `Build Daily Digest` → `.slice(0, 8)` |

> Changing `SYSTEM_PROMPT`? Keep the last line (`Reply with JSON using exactly these keys…`) intact so
> the JSON schema the parser expects stays in the prompt. For OpenAI `json_object` mode the word
> "JSON" must appear in the prompt.

---

## 9. Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| HTTP node: `401 Unauthorized` | Header credential is not `Bearer …` | Edit the HTTP Header Auth credential: Name `Authorization`, Value `Bearer <key>` (with the space) |
| HTTP node: `404` or `model_not_found` | Wrong `aiBaseUrl` / `aiModel` pair | OpenAI: `https://api.openai.com/v1` + `gpt-4o-mini`. Groq: `https://api.groq.com/openai/v1` + `llama-3.3-70b-versatile` |
| HTTP node: `400` about `response_format` | Model does not support JSON mode | Pick a model that supports it, or remove `response_format: { type: 'json_object' }` from the `AI Triage` **JSON Body** expression |
| Rows appear with category `fyi` and action `Review manually`, confidence 0 | The AI call failed (key, quota, model) | Check the `AI Triage` node output for the error message; fix credentials/model; rows keep working from then on |
| Google Sheets: *"Column names were updated after the node's setup"* | Header row doesn't match the 14 names/order | Fix row 1 (see step 1) or re-select the sheet in the node's **Document / Sheet** fields |
| Google Sheets: `Unable to parse range` | Tab is not named `TriageLog` | Rename the tab or change `logSheetName` in **Config** |
| Slack: `channel_not_found` | Bot is not in the channel, or channel name typo | `/invite @your-bot` in the channel; use the exact channel name with `#` in **Config** |
| Slack: `not_in_channel` | Same as above | Invite the bot to both channels |
| No Slack digest at 08:00 | No rows with today's date, or timezone mismatch | Check **Workflow Settings → Timezone** and the `date` column values |
| Nothing happens for new mail | Trigger filters exclude it, or workflow is not Active | Check `Gmail Trigger` → Filters → `q`; toggle **Active** |
| Digest mentions today but the row has yesterday's date (or vice versa) | Workflow timezone vs your local timezone | Set **Workflow Settings → Timezone** to your timezone |

---

## 10. Live check (2 minutes)

After the first manual run, send yourself a test email (from another address) that contains the
word "urgent" and a clear deadline. Within about a minute the workflow should:

1. write one new `TriageLog` row with `category = urgent` and `urgent = TRUE`,
2. post one 🚨 Slack message to `urgentChannel`.

Then click **Execute workflow** again at any time to re-read today's rows and post the digest.

---

## 11. Limits and notes

- **Read Triage Log loads the whole TriageLog tab** each digest run. Fine up to a few thousand rows;
  delete or archive old rows when the sheet grows.
- **Zero rows today** → the digest branch ends quietly (no "0 emails" message, because the Code node
  receives no items).
- **Gmail is read-only.** No Gmail send/delete/archive/label action exists in this workflow.
- **One email in, one row out.** If the Google Sheets write fails, that execution stops with the error
  visible in the execution list — check the Config values, then re-run.
- **AI cost**: one short `/chat/completions` call per new email (body ≤ 4,000 chars, answer ≤ ~80 tokens).
- **Message formats**: the AI response is expected as JSON. Every validation failure degrades to a
  logged `fyi` row rather than losing the email.

---

## 12. How this pack was validated

- `python3 -m json.tool` — valid JSON.
- Node-schema check against `n8n-nodes-base` 1.123.111: 8 functional node types and their
  `typeVersion`s supported, required parameters present, connections valid, expressions balanced.
- n8n CLI import (`n8n import:workflow`) into a clean n8n 1.123.111 instance — imported without errors.
- All three Code nodes executed inside n8n 1.123.111 with mocked Gmail / AI responses / sheet rows and
  the real Config node: 6 emails → 6 rows, categories correct, broken JSON → `fyi` fallback,
  yesterday's row excluded from today's digest; the two If conditions branched correctly.
- 51 offline assertions on the Code node logic (`build/test_code_nodes.js`).
- Live Gmail, Google Sheets, Slack and AI endpoints were **not** connected during testing — that
  requires your own accounts; see the live check in section 10.
