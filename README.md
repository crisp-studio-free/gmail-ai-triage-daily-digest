# Gmail AI Triage + Daily Slack Digest — n8n Workflow

An importable **n8n** workflow that reads every new Gmail message, classifies it with an AI model
(`urgent` / `customer` / `finance` / `action` / `fyi` / `spam`), logs it to Google Sheets, sends a
Slack alert the moment something is urgent, and posts **one compact daily digest at 08:00**.

Gmail is **read-only** here: the workflow never sends, deletes, archives or labels email.

---

## What's in this pack

| File | What it is |
| --- | --- |
| `workflow/gmail-ai-triage-daily-digest.json` | The importable n8n workflow — 13 functional nodes + 4 sticky notes |
| `docs/SETUP-GUIDE.md` · `docs/SETUP-GUIDE.pdf` | Step-by-step setup (10–15 minutes) |
| `samples/sample-emails.json` | Six sample emails in Gmail Trigger output shape |
| `samples/sample-ai-responses.json` | AI responses used by the tests (valid, code-fenced, broken) |
| `samples/sample-sheet-rows.csv` | The 14 `TriageLog` columns with sample rows |
| `samples/sample-digest.txt` | What the 08:00 Slack digest looks like |
| `samples/sample-slack-alerts.md` | The urgent Slack alert format |
| `assets/` | Cover images, thumbnail and the workflow map |

---

## How it works

```
Gmail Trigger ──┐
                ├─▶ Config ─▶ Is a new email? ──true──▶ Prepare Email ─▶ AI Triage ─▶ Parse AI Result ─▶ Log to TriageLog ─▶ Urgent? ─true─▶ Slack: Urgent Alert
Daily Digest ───┘                               │
  (08:00)                                      └false──▶ Read Triage Log ─▶ Build Daily Digest ─▶ Slack: Daily Digest
```

1. **Gmail Trigger** (polls every minute) picks up new incoming email. Your own mail, chat,
   promotions and social-category mail are skipped by the search query.
2. **Config** — one Edit Fields node holds all six settings (AI base URL, model, spreadsheet ID,
   sheet name, two Slack channels).
3. **Is a new email?** — routes Gmail items to the triage path and the 08:00 schedule item to the
   digest path. One entry point, no duplicated config.
4. **Prepare Email** (Code) — normalises the message (sender, subject, text or HTML body, local date,
   Gmail link) and builds the AI prompt.
5. **AI Triage** (HTTP Request) — POSTs to any OpenAI-compatible `/chat/completions` endpoint and asks
   for strict JSON: `category`, `urgent`, `summary`, `action`, `confidence`.
6. **Parse AI Result** (Code) — validates the model output, strips code fences, clamps values and
   falls back gracefully (`fyi` + "Review manually") if the AI call fails. No email is lost.
7. **Log to TriageLog** (Google Sheets → Append Row) — 14 columns mapped by header name.
8. **Urgent?** → **Slack: Urgent Alert** — one Slack message per urgent email.
9. **Daily Digest (08:00)** → **Read Triage Log** → **Build Daily Digest** → **Slack: Daily Digest**
   — one summary message covering every email triaged today.

---

## Requirements

- **n8n 1.x** (Cloud or self-hosted)
- **Gmail** account → `Gmail OAuth2` credential
- **Google** account → `Google Sheets OAuth2` credential + one spreadsheet
- **Slack** workspace → `Slack API` credential (bot token or OAuth2); the app must be a member of the two channels
- **AI provider** → `HTTP Header Auth` credential (`Authorization` → `Bearer YOUR_API_KEY`); OpenAI, Groq, OpenRouter or any OpenAI-compatible endpoint

No real credentials are included — the workflow ships without credentials so n8n asks you to pick yours.

---

## Quick start (full detail in `docs/SETUP-GUIDE.md`)

1. Create a Google Sheet and rename the first tab to **`TriageLog`**. Paste this header row into row 1
   (14 columns, exact lowercase names, in this order):

   ```
   received_at	date	category	urgent	from_email	from_name	subject	summary	action	confidence	email_id	thread_id	gmail_link	processed_at
   ```

2. In n8n: **Workflows → Import from File** → choose `workflow/gmail-ai-triage-daily-digest.json`.
3. Open **Config** and fill in `sheetId`, `logSheetName`, `urgentChannel`, `digestChannel`,
   `aiBaseUrl`, `aiModel`.
4. Connect the four credentials on the nodes: Gmail Trigger; Log to TriageLog + Read Triage Log (same
   Google Sheets credential); Slack: Urgent Alert + Slack: Daily Digest (same Slack credential);
   AI Triage (HTTP Header Auth).
5. Open **Workflow Settings → Timezone** and choose your timezone (the 08:00 digest and the "today"
   filter use it).
6. Click **Execute workflow** once to test, then **Activate**.

---

## Verified before shipping

- `python3 -m json.tool` — valid JSON.
- Node-schema check against `n8n-nodes-base` (n8n 1.123.111): all 8 functional node types and their
  `typeVersion`s are supported; required parameters present; connections valid; every `{{ }}` expression balanced.
- Imported with n8n's own CLI (`n8n import:workflow`) into a clean n8n 1.123.111 instance — no errors.
- All three Code nodes **executed inside real n8n 1.123.111** (test harness with mocked Gmail, AI
  responses and sheet rows, using the real Config node): 6 sample emails → 6 rows, categories correct,
  broken AI JSON falls back to `fyi`, yesterday's row excluded from today's digest.
- **51 offline assertions** (`build/test_code_nodes.js`) on the Code node logic: sender parsing
  (mailparser object and plain string), HTML-only body stripping, 4,000-character truncation, invalid
  dates, code-fenced JSON, unknown categories, confidence clamping, string `"TRUE"` urgency, >8-row
  overflow line, empty input.
- **Not tested** against live Gmail / Google Sheets / Slack / AI accounts — those need your own
  credentials. The setup guide ends with a 2-minute live check.

## Known limits (honest)

- `Read Triage Log` loads the whole `TriageLog` tab on each digest run. Fine for thousands of rows;
  archive or clear old rows when it gets big.
- On a day with zero rows, `Read Triage Log` returns nothing, so the digest Code node does not run
  and no Slack message is posted.
- The Gmail Trigger skips `promotions` and `social` category mail and your own `from:me` messages by
  default (Gmail query in the trigger: Filters → `q`). Clear the filter if you want everything triaged.
- Body text sent to the model is cut at 4,000 characters. The prompt is in the `Prepare Email` Code node.
- A failed Google Sheets write stops that execution (so a wrong spreadsheet ID is obvious and can be
  fixed); a failed AI request does not stop it — the email is logged as `fyi` with `Review manually`.
- The digest lists the 8 most important rows (urgent first); the rest are counted in the `…and N more`
  line.

## License

One purchase covers one n8n workspace (and the projects you run for your own business or clients).
You may edit the workflow freely. You may not resell or redistribute the workflow JSON, the guide or a
lightly modified copy as a template, bundle or freebie. See `LICENSE.md`.
