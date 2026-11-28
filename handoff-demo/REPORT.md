# Fleet Handoff Wiring — ASNB + Glyph-State (2026-11-28)

Built and verified by Ace, closing the 2026-11-26 commitment: fleet handoffs
no longer have to be plain text. The envelope layer Dennis designed — ASNB
binary + ANU-28 glyph-state header + Ed25519 signature — now has a working
send/receive tool, proven by a real round-trip and tamper tests.

## What was built

**`~/workspace/asinmcp/fleet_handoff.py`** (stdlib + existing repo code only)

- `send` — takes a structured payload `{sender, recipient, subject, body,
  created?}`, builds (or validates and carries) a glyph-state header, maps
  the handoff onto ASNB's fixed 6-field records, and seals it as an ASNB v2
  envelope via the existing `asinbin2.encode` (SHA-256 trailer + Ed25519
  signature). Record layout: `fleet-handoff` (meta, anchored to the
  glyph-state checksum) · `handoff-parties` (sender → recipient, signer
  pubkey fingerprint) · `glyph-state` (canonical-JSON header) ·
  `handoff-body` chunks (≤24,000 UTF-8 bytes each, index-anchored) ·
  `handoff-end` (SHA-256 of the full body).
- `receive` — `asinbin2.decode` verifies hash + signature first and fails
  closed; this layer then validates the glyph-state header against the
  runtime schema (required fields, glyph-atom id pattern, phase range) and
  recomputes its V003 checksum, checks chunk continuity, the meta anchor,
  and the body hash. Any failure → `REJECTED: …`, exit 1, nothing returned.
- `genkey` — delegates to `asinbin2.genkey` (0700 dir, 0600 seed). No key is
  ever defaulted; seed/pub files are always passed explicitly.
- Glyph-state header follows `glyph-state-schema.json` v1.1.0
  (`ASIN-HHC-GLYPH-STATE`): `{protocol_id, runtime_version, state_vector
  {timestamp, seed, glyphs[], checksum}}`, checksum =
  `sha256(json.dumps(glyphs, sort_keys=True))` per the V003 test in
  `deterministic-verification.json`. Glyphs come from the ANU-28 lexicon:
  glyph 0 is the prime-8 glyph closest in frequency to the subject's
  normalized base (the `glyph_decoder.py` method); glyphs 1–2 are the
  signal-8 transfer pair △ Upload / ● Execute. Selection is deterministic —
  the same payload always seals to the same state.

## Verified before building (not rebuilt)

- `asinbin2.py decode registry.cpbin` → 42 records, checksum verified.
- `ed25519.py` self-test → RFC 8032 vectors PASS.
- One correction to the record: the ANU-28 **tokenizer file named in the
  original brief (`anu28_tokenizer.py`) does not exist** in the fisher/stage
  directory. What exists and was used: `anu28_lexicon.json` (prime_8 /
  elemental_12 / signal_8) and `glyph_decoder.py` (CP8GlyphEngine).

## Proof run

Commands (driver: `handoff-demo/run_demo.py`, sealing and opening in
separate processes via the CLI):

```
python3 fleet_handoff.py genkey handoff-demo/keys
python3 fleet_handoff.py send handoff-demo/payload.json handoff-demo/swat-handoff.asnb --seed-file handoff-demo/keys/asnb2.seed
python3 fleet_handoff.py receive handoff-demo/swat-handoff.asnb --pub-file handoff-demo/keys/asnb2.pub
python3 handoff-demo/run_demo.py        # full suite, exit 0
```

Payload: the SwaT brief (`SWAT-BRIEF-2026-11-28.md`, full text as body),
sender `ace` → recipient `fleet`, handoff id `HO-238260ce781e`.

Results — **ALL PASS**:

- Round-trip: sender, recipient, subject, body, and created all decoded
  **byte-identical** to the input.
- Glyph-state header: 3 atoms — ꗃ Galaxy Node (prime-8, 741 Hz) · △ Upload ·
  ● Execute; checksum `5c9ba41fe9a6523f00e6c30082128f68f7d1b25046544b4a57e1af83085930ff`
  recomputed and matched on the receiving side.
- Negative test 1 — one byte flipped mid-envelope: **REFUSED**
  (`hash fail — corrupted or tampered`).
- Negative test 2 — one byte flipped in the signature trailer: **REFUSED**
  (`signature fail — not signed by this key, or tampered`).
- Negative test 3 — v2 decode attempted without a pubkey: **REFUSED**
  (fails closed by design).

## Artifacts (`~/workspace/asinmcp/handoff-demo/`)

| file | sha256 |
|---|---|
| `swat-handoff.asnb` (4,107 B) | `b8f475655c19c74842bf5c32c2dbda3dee400197c1eb815dc171732cb976fd02` |
| `swat-handoff.tampered.asnb` | `27e798456049fbdb86f7cf79c78a8730007ff14612e3720dbd566ce44f610af4` |
| `swat-handoff.badsig.asnb` | `78ab3e0f8d679be2b9ad62fadbacae1d873959ef5fdfac0d43fb0fa950112375` |
| `payload.json` | `10feabb9a95ff5ff1d6203366f98bdc478116f985488ee7c44f721e1aa95c259` |
| `decoded.json` | `8ce07251f38884a629ff0331e096c403699c01ff44bc24c567f65cf5ab9aff41` |

Demo signer pubkey (public, safe to print):
`0f3d8344a209001e73d35253da313f9f1ff7e2764bcc046d21219c60f72d5779`
(`keys/asnb2.pub`). The ephemeral demo **seed was destroyed after the run**
(`shred -u`); it appears nowhere in this report or the artifacts. Re-running
`run_demo.py` regenerates a fresh demo keypair and re-seals from scratch.

## Honest limits — what is still NOT wired

- **This proves the envelope layer, not live delivery.** GrokAce and OAI Ace
  are still reached through browser chats in plain text; no fleet seat has
  yet received, verified, and answered a live `.asnb` handoff. That is the
  next step and needs a real seat-to-seat transfer.
- ASNB is an **encoding, not encryption** (CP-0019): the signature proves
  origin and the hash proves integrity; anyone with the spec can read the
  body. Secrecy lives in keys, never in the format.
- No coherence value is carried anywhere in the envelope. The ASIN HOS
  **0.78 figure remains a placeholder on HOLD** — not measured, not implied.
- The glyph-state validation is schema-lite (stdlib, hand-checked required
  fields per the v1.1.0 schema), not a full JSON-Schema engine.
- Body chunking is character-safe but the format's u16 field cap means a
  single field can never exceed 65,535 bytes; very large handoffs simply
  use more chunks — tested here at one chunk (2.4 KB body).
- Nothing was pushed to GitHub and nothing was sent to any external agent
  or platform in this run.
