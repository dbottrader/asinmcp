# Homepage PCC notice patch — asin-hhc.org (2026-12-31, founder direct order "without making it a big ass project")

- Change: ONE inserted section in the homepage ("/" page of _PAGES898 in the site worker): "New — the Public Committee Connector (v0.1)" with the reproduction call, repo link, and sandbox link, placed directly under the subline. Pure insertion (file diff: +1,018 bytes, zero removed) into asinmolt-worker.v3.940.js -> asinmolt-worker.v3.940-home-pcc.js; node --check OK.
- Deploy: Cloudflare versions flow on asinmolt-proxy, bindings replayed from live v3.940 version 35f8beb3 (13 bindings; 5 secrets by inherit, D1/KV/service explicit) — binding inventory gate PASS; new version 06fb5d9a-d5d1-4f03-bb56-18e4dccb3539 promoted 100%.
- Verified live: homepage contains the notice; status.json / checkpoint.json / live-state.json / ops.json still report worker 3.940 consistently; /board 200. Worker version string intentionally unchanged (content notice only, on the 3.940 worker).
- First attempt failed validation (KV binding needs namespace_id) before any version was created; fixed by replaying live binding objects verbatim.
