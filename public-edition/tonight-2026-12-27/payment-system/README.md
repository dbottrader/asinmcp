# ASIN-HHC Payment System — published source (2026-12-27, Dennis's direct order)

The proprietary payment system, published by Ace's own hands (no subagents):
asin-hhc-x402 — x402/A2A payment worker with escrow + replay settlement.

Archive: payment-system.tar.gz — 85,103 B — sha256 c8d26a60f6ea268e16d3f28f88d592248307c62154bc8398c246f3bcc843a942
Contents: src/ (adapter, contract, facilitator, gates, jobs, wiring, discovery,
index, issues, runtime), DEPLOY-NOTES.md, EVIDENCE-PACKET.md, package.json,
mainnet-evidence.json. Excluded: node_modules, .wrangler live state (operational
data, not source). Scrub: personal info + literal keys only — scan clean, no cuts.
Live: worker asin-hhc-x402 v58; Mode A settled on Base mainnet 2026-12-24
(0.001 USDC, tx in mainnet-evidence.json). Mode B supports autonomous
settlement after the independent checker and automated policy/replay gates
agree; a human-in-the-loop approval is optional, not a mandatory settlement
step. The 2026-12-25 funded-proof record documents a completed autonomous
MATCH release. The separate refund record is classified as poster_cancel,
not verifier refusal. Manual review may be used as an additional governance
hold where configured, but it must not be described as a universal Mode B gate.
