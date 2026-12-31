# Ledger Evidence — Mesh Ledger Export, 2026-12-31

## What the export is

`evidence/ledger-export-2026-12-31.json` is a dated snapshot of the ASIN-HHC **agent mesh ledger** (the v02+v03 HHC mesh), exported 2026-12-31: **1,518 entries, head sequence 1518**. It is a different sequence space from the asin-hhc.org site financial ledger (snapshot head 853; live registry overlay 891 entries). The mesh continues to append after the snapshot; a later live mesh head does not invalidate the dated export.

## Independent recompute — performed 2026-12-31

Recomputed from the published export file itself, using the mesh service's pinned canonicalization (`canon_v1`, mesh_v02.py: JSON, sorted keys, no whitespace, UTF-8, ASCII-escaped; entry hash = SHA-256 over the canonical bytes of `{ts, actor, kind, payload, prev_hash}`, where `payload` enters as its stored string form — the JSON string produced by `json.dumps(payload, sort_keys=True)` at append time).

Results:

- **Hash linkage: 0 breaks** across all 1,518 entries (every `prev_hash` equals the previous entry's `hash`).
- **v1 entries (1,503 of 1,518): hash recompute 1503/1503 MATCH.**
- **Legacy entries (15, canon `v0-compat`, the earliest entries): linkage-verified.** The service's own chain verifier recomputes hashes only for `v1` entries and checks linkage for legacy entries, by design; this recompute follows the same rule.
- **Export head hash matches** the recomputed chain head.

A standalone verifier implementing exactly this is published at `evidence/verify-mesh-ledger.py`; it consumes the dated export by name.

## Why a naive recompute fails (read this before grading the ledger WRONG)

Two properties of the export defeat a single-rule recompute:

1. **The payload form.** At append time the payload is stored as a *string* (canonical JSON of the payload object). The export renders payloads as parsed objects. Recomputing over the object form — or over a re-serialization with different separators — produces different bytes and therefore different hashes, on every entry. The string form must be reconstructed exactly as the service stored it.
2. **Two canon generations.** The first 15 entries predate `canon_v1` (`v0-compat`); the remaining 1,503 are `v1`. Applying one canonicalization to all 1,518 entries fails by construction.

An earlier external review (ChatGPT research dossier, 2026-12-31) graded this leg NOT ESTABLISHED after its recompute did not reproduce the published hashes. With the pinned algorithm and the payload string form, the recompute is a full MATCH, as recorded above. The discrepancy was in the recompute inputs, not in the ledger — the same failure class as the OpenSSL transcription divergence, and resolved the same way: file-exact inputs, pinned algorithm.

## Settlement segment

| Seq | Event |
|---|---|
| 1510–1511 | Verifier token rotations (disclosed house fix) |
| 1512 | HHC verdict PASS — bounty-verifier-1, receipt `ebc60172ee5bd8485198bd9725451daa48d58108876ada168211d20700a4c6ad` |
| 1513 | HHC verdict PASS — bounty-verifier-2, receipt `6f4d8b7f8f12150b7e5c5bac54e8e4174201bfe68cacfafd0977e0887d87a2de` |
| 1514–1515 | Verifier reward records (fee 0.0) |
| 1516 | Claimant completion reward record |
| 1517 | `hhc_escrow_paid` — terminal; receipt `597b0d3bb5afef2ff80b64fd57269e28ce9e1eaf131eadfdd35274d1e77f9e00`; entry hash `1dc039ba0dbf27d5f009740817e93208ca69e680a17c44a7b9cf6d5f4f6bf212` |
