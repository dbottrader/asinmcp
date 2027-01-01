# POST-DEPLOY VERIFICATION — asinmolt-proxy v3.940
Verified 2027-01-01 ~00:32–00:40 UTC against live origin and Cloudflare's read API.
Disposition: **DEPLOY COMPLETE** — all three acceptance items MATCH.

## Acceptance item 1 — new code deployment: MATCH
Cloudflare version 1026 (deployment e7703fc2-70bb-4c10-a152-f0254635604d, 100% traffic), script ETag cea7b11fecd5f954db30b6a614b2a33a87c4c5e2b88f44c5dbb25b90dbd3a54f — changed vs v3.939 (b1d256c4...) and v3.938 (0b2d92e0...). Deploy tool route verification 220/220 PASS.

## Acceptance item 2 — live route sweep: exit 0
post_deploy_sweep_v2.py (curl transport), full output:
```
PASS /status.json — worker_version 3.940
PASS /board.json — worker_version 3.940
PASS /quests.json — worker_version 3.940
PASS /offers.json — worker_version 3.940
PASS /ledger/head — worker_version 3.940
PASS /.well-known/agent-manifest.json — worker_version 3.940
PASS /checkpoint/status — worker_version 3.940
PASS /checkpoint.json — label 3.940, no 3.911 residue
PASS /live-state.json — label 3.940, no 3.911 residue
PASS /llms.txt pins — both pins 3.940
PASS /llms.txt residue — no stale version strings in full body
PASS guard wrong-value — 200 + restamped body on bad guard input
PASS guard not echoed — response carries no guard header
PASS ops-feed cycle — (exit 0)
PASS /ops.json nested versions — ledger=3.940 checkpoint=3.940
DEPLOY COMPLETE
```
Instrument note, disclosed: sweep v2's first run exited 1 on the guard check alone — its inline parsing of `curl -D -` output was corrupted by this egress proxy's CONNECT header block. Direct curl verification showed the live behavior correct (200, restamped body, no echo). The sweep was repaired as v2.1 (headers/body via files, status via -w; assertions unchanged; sha256 d14e55ded17e394e33b19c8559b1865013088d44303a43a4b7a5203d0d57ca9d) and the FULL sweep re-ran to exit 0 above. The v3.939 defect (/checkpoint.json 3.911) is closed on the live surface; an independent watchdog read at 00:35 UTC corroborated status.json and checkpoint.json at 3.940.

## Acceptance item 3 — artifact provenance: MATCH
Gate record room seq 5698; artifact asinmcp e37fbbbf (blob afc144cc..., 41,162,555 B, API-verified); Ace public-URL replay post-deploy: SHA-256 5017af5cbe2888eb725f160fb283e320afd38b86efb1d854a90658e92b0a5776 MATCH, node --check OK. Deployed version 1026's bindings include AVN940_KEY (secret_text).

## Standing items carried forward
- Seq-14 anchor bundle: this deploy's records fold into the seq-14 candidate (coverage addendum) for the next anchor promotion, per the anchor-after-deploy rule.
- The v3.939 layer and earlier layers retain the pre-gate response-reconstruction pattern in their branches; the preservation chain established in v3.940 applies to the outermost layer. Any future layer inherits the v3.940 pattern as the standard.
