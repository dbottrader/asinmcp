# DEPLOY RECEIPT — asinmolt-proxy v3.938, 2026-12-31
Founder deploy order 2026-12-31 ("deploy all in sequence"). Base v3.937.
Built worker sha256 ec6e33855c0727c089e9a4a2d8c47367108e71cdfae7972e6958f3053b28f8c9.

## Gate
GPT review of the builder (asinmcp site-builds/v3938/build_v3938.py):
v1 REJECT — the layer's recursion guard was a client-spoofable static
header; fixed forward in v2 (guard = AVN938_KEY runtime secret binding,
set via the Cloudflare secrets API pre-deploy; value never in source or
any repo; layer self-disables if the binding is absent). GPT re-review:
PASS (verbatim). Room PASS seq 5142. Deploy ran --gate-v2
--pass-ref 5142 --wake-reconciled; the deploy process was interrupted
by a runtime restart during its verification phase — outcome verified
independently against the live site (below) rather than assumed.

## Live verification (2026-12-31, post-deploy, from origin)
- /checkpoint/status: counts_as_of 2026-12-26, house_avn_escrow 2,
  reconciled_settled_total 8, worker_version 3.938 — all DERIVED at
  serve time from live /ledger/head (was: 2026-12-22 / 1 / 7 / 3.847).
- /.well-known/agent-registration.json: reconciled_settled_total 8.
- /.well-known/jwks.json?x=1: 200 (was 400).
- /enterprise: jettyfinchai (seq 827) + heru-cloud-agent-2026 (seq 853)
  settlement rows present, tx/block values from the ledger entries.
- /llms.txt header pin: worker_version 3.938; /board.json 3.938.
- Spoof check: GET /checkpoint/status with header
  'x-avn-938-guard: 1' returns the TRANSFORMED response (total 8,
  worker 3.938) — the gate defect is closed in production.
- Untouched by design: dated snapshot boilerplate in /status.json tool
  notes (append-only doctrine); /llms.txt query-variant queue item NOT
  REPRODUCED live, no change made. The public mirror fork
  (asin-hhc-mirror.asin-hhc.workers.dev) remains the v3.937 snapshot —
  a fork, not a replica.
