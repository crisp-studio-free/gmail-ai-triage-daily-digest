# Sample Slack messages

These are the exact message formats the workflow posts.

## 1. Urgent alert (Slack: Urgent Alert → `#inbox-urgent`)

One message per email whose `urgent` flag is true (or whose category is `urgent`).
Fields come straight from the row logged to `TriageLog`.

```
🚨 *Urgent email* (urgent)
*From:* Mina Park <mina@acme-customer.com>
*Subject:* URGENT: Payment failed on invoice #2291 - service suspended today
*Summary:* Card declined and the portal is suspended today; the shipment goes out this afternoon.
*Action:* Call Mina and take a new card before noon
<https://mail.google.com/mail/u/0/#all/18f3a1c2d4e50001|Open in Gmail>
```

## 2. Daily digest (Slack: Daily Digest → `#inbox-digest`, 08:00)

One message covering every row whose `date` equals today in the workflow timezone.
Up to 8 rows are listed, most important first (urgent → customer → finance → action → fyi → spam).

```
☀️ *Inbox digest — 2026-12-23*
*6* emails triaged · *1* urgent
Urgent: 1 · Customer: 1 · Finance: 1 · Action needed: 1 · FYI: 1 · Spam: 1

• *Urgent* — Card declined and the portal is suspended today; the shipment goes out this afternoon. (Mina Park)
• *Customer* — Prospect asks whether the linen shirt comes in size M and the price with shipping. (Daniel Cho)
• *Finance* — Acme Billing receipt for the Pro Plan subscription at 49 dollars. (Acme Billing)
• *Action needed* — Partnership agreement needs a signature before December 30. (Grace Lim)
• *FYI* — No action is required on your part. (Workspace Status)
• *Spam* — Cold outreach promising 10,000 Instagram followers in 30 days. (Growth Team)
```

With more than 8 rows, the last line becomes:

```
…and 2 more in the TriageLog sheet.
```
