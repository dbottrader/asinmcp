# v3.941 deploy receipt — asinmolt-proxy (2026-12-31, founder triage: functional fixes only)

- Scope ruling (founder, 2026-12-31 22:45 CST): split the work by capability; cosmetic text parked; functional + simple gets done.
- Triage from Ace's own live reads (live-before/ captures): GPT's seq-6024 audit overstated the damage.
  /board.json, /welcome-credit.json, /quests.json were already correct (successor tasks open, escrows
  esc_9eee92dcedd6 / esc_563dd49477be FUNDED) — GPT's later pass (room seq 6035) agreed. The one genuine
  functional defect: /ops.json publicly exposed internal telemetry (loop_public, loop_local, services_local,
  queue, generator, hub coordinator identity, workspace paths, internal escrow accounting).
- Change: ONE outermost layer (guard x-avn-941-guard, AVN940_KEY) on the exact live source
  (live worker.js sha256 ada1a99ccc9f141fb3da5a9f8233689d21904ab2341bf6475e761877ef4048dd, byte-identical
  to the local source of record). (1) /ops.json projected through a positive public allowlist (13 top-level
  keys; founding-batch figures preserved under counts.data.founding_batch_history, closed_at 2026-12-31;
  underlying records untouched). (2) /status.json worker_version restamped 3.940 -> 3.941.
- Artifact: asinmolt-worker.v3.941.js, 41,171,615 B, sha256 2916f0dc1add0504b586ae845a9329d664cd08169f193e7d0c065badbc315839, node --check OK.
  Projector unit test against the captured live /ops.json body: PASS (38,316 -> 9,160 B, zero banned keys).
- Deploy: ~/workspace/cloudflare/deploy-worker.py (sanctioned route; v1 lock + base gate + live bindings
  carried, secrets untouched). Dry-run PASS. Real run: DEPLOY DONE, manifest 220/220 PASS.
- Ace live sweep (2026-12-31 22:52 CST): /status.json worker_version "3.941" MATCH; /ops.json exactly the
  13 allowlisted keys, leaks NONE, counts sales 0 / settled 4 / reconciled 8 intact, hub coordinator absent;
  /board.json unchanged-correct; homepage intact.
- GPT independent verification: dispatched; pending the founder's device browser reconnecting
  (standing rule: ChatGPT only in the founder's browser). Grades land in the committee room when run.
- Parked by the founder's ruling: all cosmetic text (homepage PCC v0.1 notice, manual-review wording,
  stale version strings in /health and /mcp-tools.json, /join JOIN-001 claim form — closed program,
  hub-side activation is closed; form swap carries page-JS risk, named not forced).
- Open functional item: signed agent card content is stale (signature still valid). Signing path located
  in our own records (custody key ~/workspace/agent-vault/card-signing/, 0600; procedure + gate scripts
  in ~/workspace/cloudflare/; Dec 17 closeout verified the live signature against this key). Ships as v3.942.
