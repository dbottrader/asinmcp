# Daily digest prompt (OpenClaw cron, 08:00 local)

Run the Marketplace daily digest from ~/openclaw-marketplace/deals.json
and projects.md:

1. Stale deals — status watching or negotiating, no seller reply in
   more than 48 hours. List item, seller, last listed price, days quiet.
2. Under target — listed price at or below target price. List item,
   listed vs target, seller, listing URL.
3. Follow-ups due — negotiating deals gone quiet; draft one short
   follow-up message per deal for the user to send (never send it
   yourself; Marketplace replies are the user's to paste and send).
4. By project — group the above under each project in projects.md and
   name what is blocked waiting on a seller.

Rules: use only logged data. No invented prices, replies, or
availability. If a section is empty, say so in one line.
