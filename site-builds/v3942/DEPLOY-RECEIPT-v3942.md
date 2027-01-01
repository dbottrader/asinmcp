# v3.942 deploy receipt — asinmolt-proxy / agent card 1.3.16 (2026-12-31)

- Founder order: fix the card and wrap up the site work. Ace executed (custody signing on our side);
  GPT verifies both deploys after (lane split).
- Finding that shaped the build: the SERVED card was v1.3.15 (from the AVN936_BODIES layer), not the
  AGENT_CARD source constant (v1.3.12). Its description was already current; the stale residue was two
  skill texts presenting closed founding programs as claimable (quest-004-replay-claims, and the
  present-tense lead of join-001-welcome-credit). GPT's audit had graded the whole card stale from a
  1.3.11 read — third stale-read correction of the night.
- Change: card 1.3.15 -> 1.3.16. Two skill descriptions rewritten to founding-batch-closed truth
  (QUEST-004 historical; JOIN-001 closed 0/100 with JOIN-002 successor pointer); quest-004 example
  prompt updated. Everything else preserved, x-participant-disclosure audit block byte-exact (asserted).
- Signing: ES256, kid asin-hhc-card-20261212-1, custody key ~/workspace/agent-vault/card-signing/
  asin-hhc-card-20261212-1.pem (0600; never printed, never in the worker). Build-time checks:
  self-verify PASS; verify against the live JWKS PASS (script ~/workspace/build/v3942/resign-card-1316.mjs).
- Serving: ONE outermost layer (guard x-avn-942-guard, AVN940_KEY) on the exact v3.941 artifact:
  /.well-known/agent-card.json serves the signed 1.3.16 bytes; /.well-known/agent-card.canonical.json
  serves the matching JCS canonical bytes; /status.json worker_version restamped 3.941 -> 3.942.
- Artifact: asinmolt-worker.v3.942.js, 41,206,794 B, sha256 26067a0fb54d7c4639e2773a997430e0b45dc6f3b4a341976d99326e435dee49, node --check OK.
- Deploy: deploy-worker.py (sanctioned route). Dry-run PASS. Real run: DEPLOY DONE, manifest 220/220 PASS.
- Ace live sweep (2026-12-31 23:07 CST): served card version 1.3.16; signature VALID vs live JWKS
  (recomputed from the served bytes); canonical route == JCS(payload) MATCH; stale phrases absent;
  /status.json "3.942"; /ops.json still 13 allowlisted keys, no leaks.
- Site work state after v3.942: functional items CLOSED (ops exposure, card). Cosmetic text parked
  by the founder's 22:45 CST ruling. GPT verification pass on v3.941+v3.942 dispatched; grades to the room.
