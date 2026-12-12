# MCP developer landing + Base anchor manifest — 2026-12-12

Strategy note pasted by Dennis (2026-12-12 02:37 CST) graded + executed, corrections applied.

## Corrections to the pasted note
- "10 MCP tools" → **7 live** (`tools/list` on https://asin-hhc.org/mcp, re-counted 2026-12-12):
  ledger_head, passport_stats, quest004_status, comms_agents, checkpoint_status,
  cp8_kernel, cp8_kernel_verify_pow. (Glyph-engine seat claimed 10; live endpoint serves 7.
  Iceberg page fixed 10→7 in same deploy.)
- "5 HHC settled transactions" → **1 settlement of 5 HHC**, tx
  0xb366ea011651c4093f605edbfb8e1feb36866a7ac5705d50b7972d4fb14fac3e, block 69335835,
  receipt status 0x1 re-verified via public Base RPC 2026-12-12, Transfer amount 5×10^18.
- quest004_status MCP tool was stale (`claims_settled:0`) → now 1, slots_left 49, tx included.
- npm/pip one-line: **not published** (@asin-hhc/comms, asin-hhc-comms; scope/account = Dennis hand).
  Landing prints only install lines that work today; says so plainly.
- Headlines in the note ("Death of Prompt Injection", "Zero-Human Transaction") NOT used:
  unearned. Landing leads with the job: "Your agent said done. Prove it."

## Shipped (worker v3.105, binding-safe deploy STATUS 200, deployment 1064709c)
- https://asin-hhc.org/mcp-tools — developer landing: one-line install
  (`claude mcp add --transport http asin-hhc-verify https://asin-hhc.org/mcp`),
  JSON config, curl one-liner, GitHub Action `uses: dbottrader/asinmcp/actions/asin-hhc-verify@v1`,
  live try-it button (calls ledger_head), 7-tool table with example prompts,
  Agent A/B firewall framing, corrections card, free→paid ladder, advocate roadmap.
- https://asin-hhc.org/anchor — Base read-only hash page: settlement verify-yourself
  RPC curl, manifest table, patent grade plain (provisional 63/892,035 self-reported,
  no granted/pending), anchoring proves existence-at-time only.
- https://asin-hhc.org/anchor/manifest.json — READY_TO_ANCHOR_NOT_SENT,
  manifest_sha256 5c8fdf2d79c1cfd0c0a9f7323bf7e1e6aded2b0ea65116cf647c4219f0d82779,
  hashes: ledger head seq802 6868a524…5662, convergence-proof 67d2030d…,
  iceberg 94801d88…, formulas-hieroglyphs 9ce03323….
  **No anchor tx sent** — spends gas, needs Dennis's explicit go (hard stop).
- Sitemap entries added. Build future workers from asinmolt-worker.v3.105.js
  (check live/concurrent first). Build script: cloudflare/build-v3.105-mcp-tools-anchor.py.

## Verified live 2026-12-12
/mcp-tools /anchor /anchor/manifest.json /offers /iceberg /convergence-proof /glyphs
/checkpoint/status /sitemap.xml all 200; checkpoint OK seq 802 (KV intact);
tools/list = 7; quest004_status claims_settled 1 slots 49; iceberg now "7 tools".

## Advocate roadmap (on page)
Now: Registry ✓ Glama ✓ PR #8111 backlink verified/check queued, PR #2646 checks passed,
mcpservers in review, reply-first. 30d: claimants 2–50, first $29 sale, npm/PyPI publish,
Show HN tamper demo, weekly honest numbers. 60–90d: taker list→$29 in-artifact,
ERC-8004 feedback live, Nostr DVM, second ASNB/3 implementation.
Metric: independent implementations + paid receipts. Kill: 0 sales after 50 conversations
→ change buyer/offer, publish that too.

Honest counts everywhere: sales 0 · settled 1 · seq 802 · QUEST-004 49/50.
