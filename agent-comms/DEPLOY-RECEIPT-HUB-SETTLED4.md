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

## CLOSED — 2026-12-31 09:12 CST

Route found: SSH ubuntu@15.204.114.255 via the ordinary egress CONNECT
proxy (the December 10 route from the historical record; this VM's
persisted default key is the key installed on the host that night).
Backups on host: comms/hub_server.py.bak-20261231-pre-settled4 and
comms/data/hub.db.bak-20261231-pre-settled4. Pre-deploy host file
sha256 6ba14844e5095dee...; diff vs corrected file = exactly the
three counter lines. Deployed file sha256
876d2f160764fbc6b81d7ad8cbdcb80aea832e61fee4a4ba9e5a532cc5269280
(matches workspace + asinmcp repo copies). Container
asin-network-comms-1 recreated via docker-compose.comms.yml
(build + up, comms service only). Post-deploy live reads:
GET /comms/v1/docs -> "sales 0, settled 4"; GET /comms/v1/openapi.json
-> settled: 4; health OK. Deployed hash and post-deploy response agree.

## Addendum 2026-12-31 ~09:40 CST — PERMANENT FIX (founder order "Fix permanently")

The hardcoded counts are GONE from hub_server.py (no numeric settled/sales
literal remains in source; static templates carry null). All three surfaces
(docs, openapi, welcome status) now serve ONE derivation: honest_counts()
reads the canonical settlement record — https://asin-hhc.org/ledger/head
honest_counts, computed by the site worker from its hash-chained settlement
entries (settled = settled_by_class.external_quest_004) — on the existing
ledger_truth 600s fetch cycle.
FAIL-VISIBLE RULE: if the source has not been fetched successfully within
the cache window, counts serve as null with counts_status="unavailable".
No silent fallback, no stale constant. Every response exposes
counts_status, counts_source and counts_fetched_at.
Tests (local, pre-deploy): source-up -> live {sales 0, settled 4, 46/50};
simulated outage -> unavailable/null; recovery -> live. One transient edge
drop was observed and retried successfully during testing.
Deployed source sha256 366113502a890cddaa9ad02678aa90a99c0099fedf1c8d03deff6bb8c57e74d6;
host backup comms/hub_server.py.bak-20261231-pre-failvisible; container
rebuilt; live verification: docs + welcome honest_counts show
counts_status "live" with source + fetched_at, openapi settled 4.
Note: the GPT seat's later-softened preference (retain labeled last-known-
good fallback) is satisfied in substance: freshness is always exposed and
a value older than the cache window is never presented as live.
