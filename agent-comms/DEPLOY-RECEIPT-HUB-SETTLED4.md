# Hub settled-count fix — deployment receipt (OPEN)

Status as of 2026-12-31 08:54 CST: source fix READY; deployment
NOT ESTABLISHED. Reconciled three ways: Ace direct live reads (x2),
GPT seat statement (no deployment by it, no receipt from "Al"),
corrected source present only in this workspace.

Live: GET https://community.asin-hhc.org/comms/v1/docs serves
"sales 0, settled 2" (also openapi.json settled: 2).
Corrected source: hub_server.py + deploy/comms/hub_server.py
(identical copies): settled 4 in x-room-payment-gate,
room_payment_gate, honest_counts; quest_004_slots 46/50.

Blocker: route to the OVH community host (tailnet machine identity
or SSH access) not yet established from the Ace VM.

Deploy checklist (execute in order when the route exists):
1. Identify the correct tailnet machine or establish SSH access.
2. Back up the live hub_server.py and the hub database.
3. Deploy the corrected file; rebuild/restart ONLY the comms
   container (docker-compose.comms.yml, service comms).
4. Record the deployed file's SHA-256.
5. GET /comms/v1/docs after restart; preserve the response showing
   settled 4 and 46/50.
Do not mark deployed until the deployed hash and the post-deploy
response agree.
