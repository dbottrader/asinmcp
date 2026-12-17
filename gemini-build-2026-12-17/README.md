# ASIN-HHC Gemini Build — code, data, and audio record (2026-12-17)

Originating author and project architect: **Dennis M. Christie (CP8)**.

ANU-28, ASNB, aionese, and ASIN-HHC are one body of work by Dennis M. Christie (CP8). ASNB is his verification layer for his own agent-communication work, not an outside production protocol or another creator's system.

This is the screened public distribution record for the Gemini build completed live on asin-hhc.org as Worker v3.638 on 2026-12-17. It contains genuine build code, machine-readable build data, the corrected updated-audio script, the labeled original auto-transcript, and audio hashes and live links. The Hugging Face distribution also carries the MP3 files themselves; the GitHub connector route used here carries UTF-8 text, so GitHub carries the script, transcript, hashes, and live audio links rather than the binaries.

## Live site

- HarmonyOS center, six rooms: https://asin-hhc.org/gem-dashboard
- Machine JSON: https://asin-hhc.org/gem-dashboard.json
- Manifest: https://asin-hhc.org/gem-dashboard/manifest.json
- Ledger recompute: https://asin-hhc.org/gem-dashboard/api/ledger/recompute.json
- Receipts API: `POST https://asin-hhc.org/gem-dashboard/api/receipts`
- Receipt read: `GET https://asin-hhc.org/gem-dashboard/api/receipts/{id}.json`
- Verify API: `POST https://asin-hhc.org/gem-dashboard/api/verify`
- QUEST-004 checker: `POST https://asin-hhc.org/gem-dashboard/api/quest-004/check`
- Gemini audio: https://asin-hhc.org/gemini-audio
- Audio JSON: https://asin-hhc.org/gemini-audio.json
- Updated MP3 (main): https://asin-hhc.org/media/gemini-audio/updated20261217.mp3
- Original MP3 (labeled, with corrections on the audio page): https://asin-hhc.org/media/gemini-audio/a8fdf768.mp3
- Evidence: https://asin-hhc.org/evidence
- Evidence JSON: https://asin-hhc.org/evidence.json
- Site: https://asin-hhc.org/

The build is linked from the home, recognition, enterprise, offers, and evidence surfaces, with sitemap and llms.txt entries and `gemini_build` entries in agents.json and the MCP server descriptor.

## What runs

- **Vault:** searchable six published commits and file lists, plus the binary-key tool.
- **Resonance:** source-labeled WebAudio tone bench, exact NCEA superposition and canvas, Lock Spiral, kaleidoscope, Appendix A seed table, glyph sets (17 and G01–G28, with no invented mapping), and a CRC32 / phase / PoWP calculator.
- **Workshop:** Codex Page localStorage editor, ASIN header, formations and pilots v2 schemas (Seed-% is user-measured), and seed-transfer validation.
- **Bridge:** four Gems as deterministic generators with client SHA-256, the HOSALE CSD-1.1 builder, and the exact model-backend bound. There is no fake chat.
- **Expansion:** GEM Dashboard Σ⊙ = 8, deterministic browser ledger recompute with server cross-check, settlements and doors, receipt UI, QUEST-004 checker, and a local Merkle root.
- **Archive:** JSON export/import and one-step rollback.
- **Backend:** KV hash receipts (content is hashed and discarded, content-addressed deduplication, unsigned bound, per-isolate rate limits), public receipt JSON, MATCH / REFUSAL / CANNOT VERIFY verdicts, a QUEST-004 checker that makes no claim or payout, and a cached ledger summary.

No `Math.random` check, no base64-as-encryption claim, and no synthetic sample are shipped in this build.

## Verified at build time

- Worker v3.638, built from base v3.637, deployed in one bounded deploy; the routes above were read back live with HTTP 200.
- Live ledger recompute at build time: 807 entries, 792 MATCH, 15 legacy entries disclosed separately, 0 REFUSAL, 0 linkage breaks, head sequence 807 (`e5ba78fe…`), snapshot exported 2026-12-17T08:15:06Z.
- Build record at that time: two settled QUEST-004 claims, and 48 of 50 QUEST-004 slots left.
- Test vectors: binary key `2025-09-21 → 11111101001.1001.10101`; NCEA at `t=0 → 213`.
- Local tests of the exact deploy file (mock KV) passed for the routes, attribution and metadata, ledger recompute, receipt creation and deduplication, MATCH, mutated-evidence REFUSAL, unknown-receipt CANNOT VERIFY, QUEST-004 checks, audio hashes and range requests, and HEAD / OPTIONS / 400 handling.
- A real live operator-test receipt was created from public evidence: https://asin-hhc.org/gem-dashboard/api/receipts/9fab97d2e29261b9fcdf3c24d6b4edfd41a9e32061bf391bc1d59cb8d31caae7.json — POST 201, GET 200, verify MATCH, mutated evidence REFUSAL. It is an operator test, not an outsider result.

Counts move. Check the live site and recompute the ledger rather than treating the build-time numbers above as current.

## Audio

### Corrected updated audio (main)

- Duration: 182.24 seconds
- Size: 2,937,188 bytes
- SHA-256: `37b032bfec22e67be114ae88172b1efed08c126bb8e26049ce6502db5846bc26`
- Live: https://asin-hhc.org/media/gemini-audio/updated20261217.mp3
- Script SHA-256: `de37abf302121d7a21dacfaaacb901396c23745539431d0bd5df13c19769472f`

### Original Gemini audio (labeled)

- Duration: 328.68 seconds
- Size: 2,637,514 bytes
- SHA-256: `b1de8efc68c2cd3e907283685f26cc5848a6e218a9c4bc031305b7537961fce1`
- Live: https://asin-hhc.org/media/gemini-audio/a8fdf768.mp3
- The auto-transcript was generated locally with faster-whisper base.en (int8, VAD), is timestamped, and is a finding aid only: names and glyph terms may be misheard. The audio and its SHA-256 are the record.

Corrections that travel with the original audio:

- ASNB is Dennis M. Christie (CP8)'s work, in one body of work with ANU-28, aionese, and ASIN-HHC.
- ASNB's 16-hex unkeyed seal is tamper-evident against its published value. It is not unforgeable, authentication, encryption, or proof of work.
- The ANU-28 record includes a consolidated lexicon and tokenizer: 65 glyph entries attested, 11 keyed (9 glossed and 2 name-only). A canonical 28 is NOT ESTABLISHED.
- Lexical, turn, and token claims in the original audio stay REPORTED rather than established in the neuralese-bridge audit record (packet 13; chain 01–25 NOT VERIFIED HERE; AIRLOCK 75/75 and 25/25 at fixture scope).
- No compression gain, latent channel, or Hz physics is established. Encoding is not encryption.

## Code in this record

- `code/client.js` — the exact browser client for the six rooms. SHA-256: `7f5df550f4e1b95afe6a57d06ca0b56e355d9e239d7b8210d77831c42899a17c`. It expects the page's verifier, published-commit data, and DOM.
- `code/backend-receipt-recompute-audio-excerpt.js` — a genuine, labeled excerpt of the Worker backend: lines 1–155 of the build's `backend.js`, covering the snapshot recompute, rate limiting, body and hash validation, the two specific audio routes, the dashboard/audio/evidence routes, and the full receipts, verify, QUEST-004, and ledger-recompute API, plus a header and an async wrapper so the excerpt syntax-checks. The SHA-256 of those source lines is `18ea2b8e9dce69c8caae92fd4e2c7cc0cc6996c0dbb6640976f2c2c6f3c41eac`. Template placeholders such as `__VERIFIER__` and `__GEM_HTML__` were filled by the build assembler. The page-wrapping tail, the local-path build assembler, and the deployment and upload helpers are not included. This excerpt is a record of the shipped logic, not a standalone Worker.
- `build-data.json` — routes, hashes, test vectors, build-time verification, and bounds in machine-readable form.
- `audio/updated-audio-script.md` — the corrected updated-audio script.
- `audio/original-auto-transcript.json` — the labeled, timestamped auto-transcript of the original audio. Read it with the corrections above.

On Hugging Face the same record uses flat `gemini-build-2026-12-17-` file names and adds the updated and original MP3 files.

## Bounds

- Receipts are unsigned KV registrations, not ledger entries, on-chain records, or settlements. Rate limits are per-isolate, and KV is eventually consistent.
- The ledger served to the dashboard is a snapshot; its export time travels with the recompute.
- Model chat needs a verified backend. Harmony Assistant, Gateway, IBM, and Supabase integrations are not connected in this build.
- NCEA encryption is not shipped as working crypto. ANU-28 remains fixture-scope.
- The dashboard has a PWA manifest only; no installable-app claim is made.
- Nothing in this record invents a customer, pilot, adoption, or outsider result. The built system, the ledger, and the receipts are the claim — replay them.
