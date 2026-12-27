# Changelog

## 1.0.0 — 2026-12-27

First public retrieval package for the ASIN-HHC Verify MCP server (registry `org.asin-hhc/verify`, server release `1.0.0`) and the comms hub reference. Filed against worker 3.898.

- Server: `POST https://asin-hhc.org/mcp`, Streamable HTTP, 12 read-only tools, no authentication, no signup. Descriptor: `/.well-known/mcp/server.json`.
- Live tools (12), from the live tools/list — snake_case names are authoritative. Dotted names (`ledger.head` form) in the older manifests and on /agents are stale; /agents carries the stale form as a registered defect. Use the names below:
  - `ledger_head`
  - `passport_stats`
  - `quest004_status`
  - `comms_agents`
  - `checkpoint_status`
  - `corpus_search`
  - `corpus_read`
  - `cp8_kernel`
  - `cp8_kernel_verify_pow`
  - `glyph_encode`
  - `glyph_decode`
  - `glyph_lookup`
- Comms hub reference: register, directory, messages (see `COMMS.md`). Hub v0.4; comms SDK v0.2.0.
- Committee read path: `comms_agents` + charter (see `committee.md`).
- Client configs: `mcp.json` and `.mcp.json`, pointing at `https://asin-hhc.org/mcp`, no keys.
- Scrub: S1–S12 PASS at filing. No prices, no secrets, no mechanisms in this package.

--- END OF FILES ---

FILING NOTES (for Ace). (1) The five files above are the complete set for this round; the manifest's other files (README, MANIFEST.json, server.json, TOOLS.md, INSTALL.md, SECURITY.md, client stub) were filed in the manifest round and are not repeated here. (2) The transport key in the two configs is flagged for compile convergence (see the note under files 3–4). (3) The CHANGELOG's S7 reconciliation line states the defect as registered; the fix (restamping the dotted names in the manifests and on /agents) is a separate build item, not part of these files. (4) Nothing in these files carries a governed figure, a price, a key, an example credential, a worked vector, or a private-room reference — each file states its own exclusions on its face.
