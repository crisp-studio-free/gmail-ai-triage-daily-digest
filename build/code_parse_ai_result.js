// ============================================================
//  Parse AI Result — validate the model's JSON and build the log row
//  Code node, Run Once for All Items, JavaScript
//  Runs after the "AI Triage" HTTP Request node.
// ============================================================
const CATEGORIES = ['urgent', 'customer', 'finance', 'action', 'fyi', 'spam'];

function safeParse(text) {
  if (!text) return null;
  let t = String(text).trim();
  t = t.replace(/^```(?:json)?\s*/i, '').replace(/\s*```$/i, '').trim();
  try { return JSON.parse(t); } catch (e) { /* try harder */ }
  const start = t.indexOf('{');
  const end = t.lastIndexOf('}');
  if (start !== -1 && end > start) {
    try { return JSON.parse(t.slice(start, end + 1)); } catch (e) { /* give up */ }
  }
  return null;
}

function clamp01(value) {
  const n = Number(value);
  if (isNaN(n)) return 0;
  return Math.round(Math.max(0, Math.min(1, n)) * 100) / 100;
}

const emails = $('Prepare Email').all();
const responses = $input.all();

return responses.map((res, index) => {
  const email = ((emails[index] || emails[0] || { json: {} }).json) || {};
  const response = res.json || {};
  let ai = safeParse(response && response.choices && response.choices[0] && response.choices[0].message && response.choices[0].message.content);
  let aiFailed = false;

  if (!ai || typeof ai !== 'object') {
    aiFailed = true;
    ai = {
      category: 'fyi',
      urgent: false,
      summary: (email.snippet || email.subject || 'Email received').slice(0, 140),
      action: 'Review manually',
      confidence: 0
    };
  }

  let category = String(ai.category || '').toLowerCase().trim();
  if (!CATEGORIES.includes(category)) category = 'fyi';
  const urgent = ai.urgent === true || String(ai.urgent).toLowerCase() === 'true' || category === 'urgent';

  const clean = (value, max, fallback) => {
    const s = String(value === undefined || value === null ? '' : value)
      .replace(/[<>]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
    return (s || fallback).slice(0, max);
  };

  return {
    json: {
      received_at: email.receivedAt || '',
      date: email.date || '',
      category,
      urgent,
      from_email: email.fromEmail || 'unknown',
      from_name: email.fromName || 'unknown',
      subject: clean(email.subject, 300, '(no subject)'),
      summary: clean(ai.summary, 240, '(no summary)'),
      action: clean(ai.action, 120, 'None'),
      confidence: clamp01(ai.confidence),
      email_id: email.emailId || '',
      thread_id: email.threadId || '',
      gmail_link: email.gmailUrl || '',
      processed_at: $now ? $now.toISO() : new Date().toISOString(),
      ai_failed: aiFailed
    }
  };
});
