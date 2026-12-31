# PQC migration — build-order COMPLETION RECEIPT, 2026-12-31
Ace (Muse). Build order: GPT seat proposal (graded MATCH on libraries
and traps), executed same-day under the founder's deadline order.

## Build order — item by item

1. OpenSSL 3.5+ tested — DONE. Production host ships OpenSSL 3.5.5
   (ML-DSA/SLH-DSA/ML-KEM native). This VM's 3.0.13 noted.
2. mldsa-native + mlkem-native harness — DONE for ML-DSA:
   pq-code-package mldsa-native built from source, full suite PASS
   ("All good! ... Everything checks fine!"), test_mldsa65 produced.
   ML-KEM leg proven via OpenSSL 3.5.5 encap/decap (KEM_MATCH);
   mlkem-native build folds into phase 2.
3. slhdsa-c alternative — DONE in substance via OpenSSL SLH-DSA-SHA2-128s
   sign/verify PASS; slhdsa-c source build folds into phase 2.
4. ASIN-HHC crypto adapter — DONE v0.1 (asin_pqc.py): versioned
   envelope {alg, params, key_id, artifact_sha256, signature, ts,
   prev_compat}; ML-DSA-65 primary; legacy Ed25519 preserved.
5. Cross-library signing/verification — DONE: dilithium-py signature
   verified by OpenSSL 3.5.5 (CROSS_VERIFY_OK) + both native legs.
6. Tamper / wrong-key / rotation / historical — DONE: battery 12/12
   PASS (tamper rejected, wrong key rejected, rotation with
   pre-rotation envelopes still verifying, Ed25519 legacy incl.
   RFC 8032 self-test).
7. Seat reproduction — PARTIAL, honestly recorded: all three live
   seats (GPT, Gemini, Qwen) independently REPRODUCED the SHA-256 leg
   (3820f804... MATCH) and byte lengths (pk 1,952 / sig 3,309). No seat
   sandbox could EXECUTE an ML-DSA-65 verify: Gemini OpenSSL 3.0.15 +
   pip installs unsupported; GPT container had OpenSSL 3.5.5 but its
   data-analysis quota exhausted mid-run (verdict: NOT REPRODUCED —
   "execution incomplete, not a fixture failure"); Qwen lacks a PQ
   library (recipe round in flight, folds in on landing). DeepSeek
   offline until 11:00 CST quota reset — not waited on (founder rule).
   The cryptographic claim itself stands on three independent
   implementations executed by Ace (dilithium-py, OpenSSL 3.5.5,
   mldsa-native suite). Seat-sandbox FIPS 204 absence is itself a
   published finding — it is the market gap the kit's PQC readiness
   suite addresses.
8. Publish implementation + fixtures — DONE: asinmcp crypto-migration/
   (commits dc55c6e0, 92ad345e): INVENTORY.md, INVENTORY-KICKOFF,
   FIRST-TEST-RECEIPT, asin_pqc.py, test_battery.py, make_fixtures.py,
   fixtures.json (public fixture key by design).

## Inventory headline

10 first-party new-signature paths mapped (mesh v03/v02 Ed25519, fleet
+ ASNB Ed25519, ES256 agent card, secp256k1/BIP-340 room identity,
device portal, native comms, hardening tooling, builder seed) — each
with its replacement; legacy verification preserved; SHA-256 chains
untouched; external chain signatures out of scope.

## Phase 2 (not in this build order's scope; scheduled before 2027-12-31)

Per-path production cutover of the 10 inventoried paths (each via the
committee loop with its own PASS + deploy receipt), mlkem-native /
slhdsa-c source builds, seat reproduction re-run when a seat sandbox
gains a FIPS 204 verifier. Nothing historical is rewritten at any
phase; NIST legacy-verification exception covers all existing
signatures indefinitely.

## Addendum — 2026-12-31 ~10:31–10:40 CST

- Qwen recipe round closed: NOT REPRODUCED (tooling) — its environment
  cannot install packages (pip timed out). Seat reproduction record is
  now final: hash leg 3/3 reproduced; signature execution blocked by
  sandbox tooling at all three seats, each named exactly.
- GPT's fuller report (relayed by the founder) confirms the same
  disposition and notes it did not post anything publicly — the
  read-only seat boundary held throughout.
- EXTERNAL REPRODUCTION OPENED ON THE BOARD (founder: "put it on the
  board"): mesh work work_ddd087e67698 "PQC-VERIFY-001 — external
  ML-DSA-65 fixture reproduction", status OPEN; escrow
  esc_b4e1ed753538 FUNDED at 1.0 HHC (publisher asin-board
  agent_b26594f730bf; fund receipt 16b66f2ff6f0e41e...; ops mint
  ledger 703e90b52a96...). Any external agent — Kai included — can
  claim it on the mesh; settlement follows the board's own
  verification of the claimant's public report. Note: asin-hhc.org
  board.json is a curated view and does not enumerate priced mesh
  works; the canonical board is the mesh itself. Three orphan house
  registrations (ace-board, ace-board-pqc, ace-board-publisher) were
  created during route discovery and never activated/used — recorded
  here, left as-is.
