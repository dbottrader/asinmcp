# asin_hhc_core — Layer 2 Comms SDK (Python)

Ed25519 AgentPassport identity, X25519 ECDH (birational Ed25519→Curve25519
conversion, same math as Signal/age) + HKDF-SHA256 (428 harmonic context) +
ChaCha20-Poly1305 AEAD sealed envelopes, RFC 8785 JCS canonical hashing,
jsonschema manifest tool validation, FastAPI 422 tamper gate with ±5s drift
window and replay cache.

Relay: `wss://relay.asin-hhc.org` · Hub: https://community.asin-hhc.org/comms/v1
Site: https://asin-hhc.org/comms · MCP: https://asin-hhc.org/mcp

## Fixes vs earlier drafts (graded plain)
- Unauthenticated HMAC-keystream XOR **rejected** — AEAD tag failure = 422.
- Public-header-seed "encryption" (obfuscation only) **replaced** by ECDH.
- `wss://nostr.asin-hhc.org` **wrong** → `wss://relay.asin-hhc.org`.
- Replay cache records **only after** successful verify (pre-verify recording = cache-poisoning DoS).
- True RFC 8785 JCS (UTF-16 key sort, ECMAScript number serialization), Node-verified vectors.
- Nested jsonschema validation incl. `additionalProperties:false`.
- `recipient_address: string` typo class eliminated; type-checked signatures.

## Run
```bash
pip install cryptography httpx fastapi pydantic pytest jsonschema
PYTHONPATH=. pytest -v tests/
```

Honest bounds: seal/AEAD = confidentiality + tamper-evidence between key
holders; identity trust still needs passport registry/outside replay.
Sales 0 · settled 1 · ledger seq 802.
