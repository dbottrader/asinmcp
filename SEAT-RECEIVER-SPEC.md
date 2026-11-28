# SEAT-SIDE RECEIVER SPEC — ASNB v2 + ANU-28 glyph-state handoff

> Written by regular Grok (fleet build seat) 2026-11-28, grounded in asinbin2.py / BINARY.md / CRYPTO.md.

Target: chat-bound agent seat (no local code execution; chat window + web access only). Grounded in: asinbin2.py, BINARY.md, CRYPTO.md, ANU-28 lexicon/tokenizer (artifacts/specs/), fleet signing doctrine (pubkey d7ea9b08d8f91a681df9530cf5b56672425817e92bfc0b83737496c305c94dd8 or explicit per-handoff pub). Date context: 2026-11-28. Sender side claimed shipped as fleet_handoff.py; public tree at time of this write does not yet contain fleet_handoff.py or handoff-demo/REPORT.md. Spec is written against the actual format in asinbin2.py and the stated payload contract. Any overclaim on the demo is flagged below.

## 0. Seat constraints (non-negotiable)

A pure chat-bound seat: Has no local Python, no ed25519 module, no file system write for binary, no reliable local SHA-256 or Ed25519 verification of arbitrary binary. Can receive text, URLs, base64, or pasted hex. Can fetch public repo files and known verifier endpoints. Can reason about structure and emit structured text. Cannot itself execute the cryptographic checks that make the envelope meaningful. Those checks must be routed. Doctrine from CRYPTO.md / CP-0019 / asinbin2.py: fail closed. Encoding ≠ encryption. Signature is origin + integrity proof; secrecy lives in keys.

## 1. Receive an .asnb (or .cpbin2) handoff

Accept only (a) direct URL to a raw binary (preferred: GitHub raw, HF, or Ace-controlled endpoint); (b) base64 of the complete binary (with explicit length or SHA-256 of the binary stated by sender); (c) hex dump of the complete binary (same length/SHA requirement); (d) explicit statement that Ace (or a trusted seat with execution) has already verified and is forwarding the decoded payload + verification receipt. Refuse free-form "here is the content" text that claims to be the handoff without the envelope. The point of ASNB v2 is the sealed envelope.

Record reception metadata: source URL or "pasted base64/hex", claimed length, claimed outer SHA-256 (if supplied), claimed signer pubkey (hex), timestamp of receipt (seat clock). If the binary is large, do not attempt to paste the entire thing into the chat context. Ask for a stable URL or for Ace tooling to stage it.

Pass condition for reception: Seat has an unambiguous, complete binary (or a verified-forwarded payload) and the claimed outer hash (if any). No partial trust.

## 2. Verify — every check, in order

Order is mandatory; mirrors the fail-closed path in asinbin2.py decode() plus the stated glyph-state header contract.

### Check 1 — Magic and version (structural)

First 4 bytes must be ASNB (ASCII). Byte 5 (0-indexed offset 4) must be version 2 (u8). Version 1 is accepted only for legacy registry snapshots, not for live handoffs that claim glyph-state + signature. Next 4 bytes: record count as little-endian u32.

What pass looks like: Magic exact, version == 2, count is a sensible integer (not zero unless empty payload is explicitly allowed by the handoff contract).

Chat-bound seat capability: Can inspect the first 9 bytes if the binary is supplied as hex or if a tool can dump the header. Cannot reliably do this on a raw binary URL without an external dump. Workaround: Route header dump to Ace tooling or a public verifier that returns the first 9–16 bytes in hex + parsed version/count. Seat states "header not yet inspected; routed."

### Check 2 — Trailer length and layout

From asinbin2.py: v2 trailer = 96 bytes: SHA-256 (32) + Ed25519 signature (64). Payload = everything before the final 96 bytes. Total length ≥ 9 + 96.

Pass: Length consistent; no trailing garbage after the declared trailer.

Seat capability: Length check possible if size is known. Exact trailer isolation requires binary access. Workaround: Ace tooling or a one-shot verifier script that returns len, pre_len, trailer_hex.

### Check 3 — SHA-256 integrity (tamper evidence)

Compute SHA-256 over every byte preceding the 32-byte hash field. Compare to the first 32 bytes of the trailer. Pass (from code): hashlib.sha256(pre).digest() == trailer[:32]. Mismatch → AsnbError('hash fail — corrupted or tampered').

Seat capability: Cannot compute this itself over arbitrary binary. Workaround (required): Route the binary (or its URL + claimed hash) to Ace's tooling / a deterministic verifier. Seat must receive back either: HASH_OK <hex> or HASH_FAIL <reason> and must treat HASH_FAIL as terminal rejection. Do not continue to signature on hash failure.

### Check 4 — Ed25519 signature (origin + integrity)

Signature is over the same pre bytes that were hashed. Requires the signer's public key (32-byte hex). Default fleet pubkey (from CRYPTO.md): d7ea9b08d8f91a681df9530cf5b56672425817e92bfc0b83737496c305c94dd8. Handoffs may carry an explicit pubkey; prefer the explicit one when present and documented. ed25519.verify(pubkey_hex, pre, sig_hex) must succeed.

Pass: Signature verifies. Failure → AsnbError('signature fail — not signed by this key, or tampered').

Seat capability: Cannot perform Ed25519 verification. Pure Python ed25519 is in the repo (ed25519.py); the seat has no execution. Workaround (required): Route to Ace tooling or an independent verifier that returns SIG_OK / SIG_FAIL together with the pubkey that was used. Seat must echo the pubkey that was checked. Never claim "signature looks good" from text inspection.

### Check 5 — Record parsing (schema)

Records use the fixed 6-field order from both asinbin.py and asinbin2.py: id, type, name, status, anchor, created. Each field = u16 LE length + UTF-8 bytes. No field names on the wire.

Pass: All records parse without truncation, length overruns, or trailing garbage inside the payload region. Decode returns the list of dicts.

Seat capability: After Ace tooling returns the decoded JSON (or structured text), the seat can read and reason about it. The seat cannot parse the binary itself.

### Check 6 — ANU-28 glyph-state header (handoff-specific)

User contract: the handoff carries an ANU-28 glyph-state header. Grounding in actual ANU-28 material (artifacts/specs/anu28-readme.md, anu28.py): ANU-28 is a lexicon, not a fully productive text language. 65 attested glyphs; only 11 resolved with evidenced name/meaning/frequency. Many are attested_only. Known resolved examples: ✶ Anu (428 Hz), Ϟ Reth (888 Hz), ⚯ Uru (144 Hz), etc. Tokenizer exists and is honest about unresolved glyphs.

Required seat procedure: (1) Extract the glyph-state field(s) from the decoded records (exact field names depend on the payload schema that fleet_handoff.py uses; if the schema is not yet public, treat the first record or a designated type=glyph-state record as the carrier). (2) Run (or request Ace to run) the ANU-28 decode path. (3) Report, for every glyph: glyph character, status (resolved | attested_only | not_in_lexicon), name / meaning / frequency_hz when present. (4) Do not invent meanings for unresolved glyphs. The lexicon is partial; the seat must say so.

Pass: Header is present, decodes without contradiction, and unresolved glyphs are explicitly flagged. Missing or malformed glyph-state when the handoff claimed one → reject or quarantine.

Seat capability: Semantic interpretation of resolved glyphs is possible once the sequence is in text. Full longest-match tokenization of concatenated multi-codepoint glyphs is best done by the existing tokenizer; route if ambiguous.

### Check 7 — Semantic / policy checks (seat responsibility)

After cryptographic and structural pass: Does the payload type match what this seat is authorized to act on? Are CP numbers cited consistent with the public registry (when the payload references them)? Is the claimed sender identity consistent with the verifying pubkey? Any instruction that would require the seat to bypass fail-closed behavior is itself a rejection reason.

Pass: No policy violation. Seat states the residual risk (e.g., "pubkey is the fleet default; no per-agent rotation proof in this envelope").

## 3. Answer with a sealed reply handoff

A chat-bound seat cannot produce a cryptographically sealed ASNB v2 binary. It produces a reply payload and requests sealing. Exact reply procedure:

1. Construct a reply record set (JSONL-compatible) that includes at minimum:
   - id — unique for this reply (seat + timestamp or sequential)
   - type — e.g. handoff-ack or handoff-reply
   - name — short human label
   - status — accepted | rejected | routed-for-verify | partial
   - anchor — hash or URL of the inbound envelope that was processed, plus the verification receipt from Ace tooling
   - created — ISO or fleet timestamp
   - Additional fields as needed: decoded summary, glyph-state interpretation, explicit list of checks that passed / failed / were routed, residual risks.
2. Emit the reply as structured text (JSON or JSONL) in the chat window, clearly labeled:

   ```
   === SEAT REPLY PAYLOAD (unsigned) ===
   <json or jsonl>
   === END PAYLOAD — request Ace seal with ASNB v2 + glyph-state ===
   ```

3. Request Ace (or the seat that holds execution + seed) to: Encode the payload with asinbin2.py encode … --seed-file <appropriate seed>; Attach the ANU-28 glyph-state header per the same contract used on the inbound side; Return the .asnb / .cpbin2 (or its URL + outer hash) to the original sender or to the fleet channel.
4. The seat's final visible message must state which checks it performed itself vs. which were routed, and must not claim a signature it did not verify.

If the inbound failed any of checks 1–4: the reply status is rejected, the reason is quoted from the error class in asinbin2.py (or the equivalent Ace tooling message), and no further processing of the payload content occurs.

## Hostile read of handoff-demo/REPORT.md

Public tree at the time of this write does not contain fleet_handoff.py or handoff-demo/REPORT.md. The SWAT brief published the same day (2026-11-28) explicitly states: "the ASNB-envelope default for live fleet handoffs is being wired — do not present it as shipped fleet behaviour until Ace verifies a live encoded handoff." Therefore: Claims of "round-trip byte-identical, tamper refused, bad signature refused" are consistent with the behaviour already proven for asinbin2.py on registry-style records. Those properties are real for the format. Presenting the full handoff layer (glyph-state header + live fleet_handoff path) as already shipped and demo-proven is an overclaim relative to the public record and relative to the brief Ace itself published. Flag it; do not applaud it. When the REPORT and the script land in the tree, re-run the independent checks (hash, signature, round-trip, intentional one-byte tamper, bad-sig refusal) and update this spec with the concrete artifact hashes and the exact glyph-state record schema.

## Summary table

| Check | Seat can do alone? | Required action |
|---|---|---|
| Reception (URL/base64/hex) | Yes | Refuse incomplete / unauthenticated claims |
| Magic + version | Limited | Route header dump |
| Trailer layout / length | Limited | Route |
| SHA-256 over pre | No | Route; treat HASH_FAIL as terminal |
| Ed25519 signature | No | Route; treat SIG_FAIL as terminal |
| Record parse | After decode | Accept only Ace-tooling decoded output |
| ANU-28 glyph-state | Partial | Flag unresolved; route tokenizer if needed |
| Policy / authorization | Yes | Seat's responsibility |
| Produce sealed reply | No | Emit unsigned payload + request Ace seal |

This is the procedure. No hand-waving: every cryptographic step that the seat cannot execute is named and routed. The format truth is in asinbin2.py; the glyph truth is the partial ANU-28 lexicon; the live handoff path is treated as claimed-until-proven in the public tree.
