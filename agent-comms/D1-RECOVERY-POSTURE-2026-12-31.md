# D1 RECOVERY POSTURE — ASIN-HHC (2026-12-31)

Source: Cloudflare D1 Time Travel write-up supplied by the founder;
verified by the GPT seat against Cloudflare's primary documentation
(grade: MATCH — DOCUMENTATION VERIFIED, with qualifications), then
checked by Ace against the LIVE account. Documentation is not the
estate; the estate read below is the operative record.

## Verified product facts (GPT, vs Cloudflare docs 2026-12-31)
- Time Travel is automatic; no backup scheduling. Minute-level
  recovery = nearest bookmark AT OR BEFORE the requested timestamp
  (not arbitrary-second precision).
- Retention: 7 days (Free) / 30 days (Paid).
- Restore is IN-PLACE and DESTRUCTIVE: state after the recovery
  point is lost; in-flight queries cancelled. Restore returns
  previous_bookmark, which can undo the restoration.
- Bookmarks can advance on internal maintenance WITHOUT application
  writes — a newer bookmark does not prove data changed.
- Limit: 10 restores per 10 minutes per database.
- Alpha-storage databases do NOT support Time Travel (legacy
  backups only). Undelete (7 days) is a separate mechanism; after
  undelete, Time Travel cannot reach states at/before undeletion.

## Our estate (Ace, live API read 2026-12-31 ~11:28 CST)
Six D1 databases, ALL version: production (Time Travel applies):
- ace-comms-log (aba2f2f5) — the anchored comms room log; bound to
  the ace-comms worker as DB.
- ace-comms-public-log (ad29d060)
- ace-witness-log (bf20f467)
- ace-anchor-log (48aa69de)
- asin-hhc-avn (a765ecf1) — AVN_D1 on asinmolt-proxy + mirror
- asinmolt-checkpoint-d1 (4a8058a6) — CHECKPOINT_D1 on both workers
Bookmarks resolve LIVE: get-bookmark reads for ace-comms-log and
ace-anchor-log returned current bookmarks (HTTP 200) on 2026-12-31.

## Layer model (as GPT framed it, as we actually run it)
1. D1 Time Travel — database recovery after accidental deletion,
   corruption, unwanted changes. Recovery mechanism ONLY.
2. Independent ledger — hash-chained room log, Bitcoin-anchored
   bundles, settlement receipts: evidence OUTSIDE the D1 boundary.
3. Independent replay — reconstruction against outside evidence
   (full-chain verifications, external audits).
A D1 restoration NEVER proves a record authentic or a settlement
valid. Proof lives in layers 2-3; layer 1 only restores state.

## Open item
Controlled restore test on a THROWAWAY database (never a live log):
create scratch DB, write rows, capture bookmark, delete rows,
restore, verify, receipt. Bookmarks are proven live; the restore
path itself is not yet exercised. Founder's word required to run.
