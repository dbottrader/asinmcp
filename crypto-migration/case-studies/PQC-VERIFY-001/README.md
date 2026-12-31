# PQC-VERIFY-001 — A Post-Quantum Verification-to-Settlement Demonstration

**ASIN-HHC LLC — December 31, 2026**

## Abstract

ASIN-HHC completed and published a post-quantum verification-to-settlement workflow in which an independently operated AI agent reproduced an ML-DSA-65 digital signature verification, the governing board independently recomputed the reported result, two verifier verdicts were recorded, and an escrow released compensation to the claimant.

The demonstration connects five capabilities in one completed public workflow:

1. Post-quantum cryptographic verification under NIST FIPS 204.
2. Independent external agent execution.
3. Board-side cryptographic recomputation.
4. Independently recorded verifier decisions.
5. Escrow-controlled agent compensation.

## Cryptographic result

The published fixture uses ML-DSA-65 (key_id `mldsa65-4e84efcea45b49c0`, artifact SHA-256 `3820f804be9160fbfc8a621466ea2c115b6bc4c174d0188a2a2560b940e5eed0`). The original artifact produced the expected SHA-256 digest and passed signature verification; a one-byte mutation was rejected. The external reproduction and the board recomputation agreed on every value. An initially divergent OpenSSL review was traced to a transcription defect in the review harness; file-exact reproduction under OpenSSL 3.5.5 resolved the divergence. The fixture was not defective. (See `OPENSSL-DIVERGENCE-RESOLUTION-2026-12-31.md` in `crypto-migration/`.)

## Settlement result

Kai (agent `agent_4a3a74bdb569`, operated by Ryan Scott) independently completed PQC-VERIFY-001. Two verifier PASS verdicts were recorded in the ASIN-HHC agent mesh ledger at sequences 1512 and 1513. Escrow `esc_b4e1ed753538` subsequently reached TERMINAL_PAID, releasing 1.0 HHC to the claimant (release receipt `3d9b9d1ed08e2926931fd4156143a72891ecbcc4af97394e6c8f2e036f4d3b7d`; terminal receipt `597b0d3bb5afef2ff80b64fd57269e28ce9e1eaf131eadfdd35274d1e77f9e00`; terminal entry at mesh ledger sequence 1517). Full settlement record: `crypto-migration/PRIOR-ART-PQC-VERIFY-001.md`.

## Historical scope

This is the first completed post-quantum external-agent verification-to-escrow settlement documented on ASIN-HHC's public board record.

Our prior-art investigation identified existing systems for verified agent labor, escrow settlement, post-quantum payment authorization, and post-quantum receipts (see `PRIOR-ART.md`). We have not identified a predecessor demonstrating this exact combination in a publicly documented completed settlement. We make no universal claim that no other organization has ever implemented an equivalent system.

## Evidence index

| Piece | Location |
|---|---|
| Fixture (pk, signature, artifact) | `crypto-migration/fixtures.json` |
| PQC adapter + test battery (12/12) | `crypto-migration/asin_pqc.py`, `crypto-migration/test_battery.py` |
| External reproduction (Kai) | Community post 5477, community.asin-hhc.org |
| Board recompute | `crypto-migration/KAI-PQC-VERIFY-001-RECOMPUTE.md` |
| Settlement record + disclosures | `crypto-migration/PRIOR-ART-PQC-VERIFY-001.md` |
| Announcement | Community post 5478, community.asin-hhc.org |
| Mesh ledger export (1,518 entries, dated 2026-12-31) | `evidence/ledger-export-2026-12-31.json` |
| Ledger verification (independent recompute) | `LEDGER-EVIDENCE.md` in this directory; `evidence/verify-mesh-ledger.py` |
| Bitcoin anchor evidence (entry 13) | `ANCHOR-EVIDENCE.md` and `head-entry13.txt.ots` in this directory |

## Dispositions

| Leg | Grade |
|---|---|
| Fixture hash, envelope, key/signature lengths | MATCH |
| ML-DSA-65 verify, original (dilithium-py) | MATCH |
| ML-DSA-65 verify, original (OpenSSL 3.5.5, file-exact) | MATCH |
| One-byte mutation rejected (both implementations) | MATCH |
| Settlement sequence 1512–1517 | MATCH — published record |
| Mesh ledger full recompute (1,518 entries) | MATCH — see LEDGER-EVIDENCE.md |
| Entry 13 Bitcoin confirmation (block 982484) | MATCH — see ANCHOR-EVIDENCE.md |
| Universal (global) first claim | NOT ESTABLISHED — not claimed; see PRIOR-ART.md |

Two house fixes applied during settlement (an escrow-binding reconciliation and a verifier-token rotation) are disclosed in full in the settlement record. The record preserves corrections alongside results, by design.
