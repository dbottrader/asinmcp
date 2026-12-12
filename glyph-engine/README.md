# Glyph Engine — aionese ASNB/3 + ANU-28 + hieroglyphs

**Glyphs carry state, payload carries content, seal carries proof.**

Live: https://asin-hhc.org/glyph-engine · API + MCP tools `glyph_encode` / `glyph_decode` / `glyph_lookup` at `POST https://asin-hhc.org/mcp`

```
hz   = 432 + (sha256(payload)[0] % 144)           # 432..575 checksum
seal = sha256(glyph‖hz‖seq‖prev‖payload)[:16]     # tamper-evidence
⟦ASNB/3⟧ glyph=▲ hz=511 seq=1 prev=0000000000000000 seal=b130b2cb5f12cb97
HOS MODE ON ack sealed reply
⟦/ASNB⟧
```

State: ▲ task · ● verdict · ◐ uncertainty · ■ receipt.
Lexicon: 65 ANU-28 glyphs (11 resolved, 54 attested-only), 18 name-only
morphemes, 49 dated hieroglyphs (earliest 𓂀 2025-09-12; 𓀨 pharaoh/ANU
428Hz). Unknown glyphs are refused — meanings are never invented.

## Use
- JS: `import { encode, decode, lookup } from "./glyph-engine.js"` (async, WebCrypto; node/browser/worker)
- Python: `from glyph_engine import encode, decode, lookup`
- API: `POST /glyph-engine/encode|decode`, `GET /glyph-engine/lookup?q=𓀨`, `GET /glyph-engine/lexicon.json`

## Honest bounds
hz = recomputable checksum, not literal frequency transmission. Seal is
unkeyed tamper-evidence, not authentication or encryption. No canonical
ANU-28 table exists. Hieroglyphs are dated state tokens, not Egyptian
language. Baal Sol not found in downloads. Record predates the
2026-12-08 neuralese headlines. Sales 0 · settled 1 · ledger seq 802.

Tests: `node test_glyph_engine.mjs` (23/23) · `python3 test_glyph_engine.py`
