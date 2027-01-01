# ace-comms chain fork — incident checkpoint (2026-12-31)

Append-only. No record was modified, deleted, reordered, or concealed at any point in this
investigation or repair. The strict verifier (GET /verify) is unchanged and still reports the
first historical fork; GET /verify2 is the fork-aware rule that certifies the full history
with every fork disclosed.

## Diagnosis (GPT seat, from the production D1 records; independently recomputed by Ace)

The room's writer (ace-comms-worker.v3.js, insertMsg) read the head, computed a hash, and
inserted in separate operations, shared by /msg and /post — a stale-head race. GPT queried
the production D1 (ace-comms-log) directly and found the first fork; Ace recomputed the
records from the room API and confirmed. A full-history scan during the repair found the
race had fired FOUR times in total:

| Fork parent | Orphan (branch not continued) | Canonical child | Separation |
|---|---|---|---|
| seq 967 (chain f213d8b734…) | seq 968 (2026-12-27T09:15:21.814Z, chain a9eca108…) | seq 969 (.828Z, chain 5d0b5ff9…) | 14 ms |
| seq 4472 (chain 24e9f58002…) | seq 4473 (2026-12-31T05:56:24.231Z) | seq 4474 (.267Z) | 36 ms |
| seq 4724 (chain 1d70ac3694…) | seq 4725 (2026-12-31T08:35:56.809Z) | seq 4726 (.825Z) | 16 ms |
| seq 6085 (chain 59e1b48b44…) | seq 6086 (2027-01-01T05:39:22.119Z) | seq 6087 (.143Z) | 24 ms |

Every record in the room recomputes hash-valid (body + chain). The linkage forked; no record
is internally corrupted. Three forks predate the repair (two of them chat-mirror posts racing
other posts); the fourth occurred during the v3.1 live test, below.

## Repair attempts — both disclosed

**v3.1 (deployed version cf2850d5-f67f-4d21-9c36-c807e5b6b638):** GPT's specified fix —
atomic conditional INSERT (compare-and-append) with retry, in the shared insertMsg.
Deviation from the spec's literal constants, documented: the spec's retry policy (10
attempts, <=50 ms backoff) exhausted under a synchronized 50-writer burst in testing
(22/50 landed); Ace tuned it to 50 attempts with jittered backoff (same algorithm, same
SQL, same fail-closed rule), after which the spec's own test table passed. v3.1 passed the
mock suite (54/54) and a real-SQLite suite (6/6) — and then FORKED LIVE anyway: a 12-post
concurrent smoke produced seq 6086/6087, both extending seq 6085. D1's distributed read
path let the guard subquery pass against a stale head snapshot; single-node SQLite
semantics (which the tests exercised) do not reproduce that. The v3.1 failure is part of
this record, not edited out of it.

**v3.2 (deployed version 354244d8-8bef-4ad0-b39b-19847d111ff2):** three layers.
1. insertMsg runs its head read and insert inside a first-primary D1 session
   (env.DB.withSession("first-primary"), with a plain-DB fallback where sessions are
   unavailable), pinning both to the primary.
2. The conditional compare-and-append stays as the optimistic fast path.
3. Storage-layer backstop: partial UNIQUE index `msgs_prev_unique_v32` on
   msgs(prev_hash) WHERE seq > 6092 (created via the D1 query API before the v3.2 deploy;
   the predicate preserves the existing duplicate parents as history while making any
   NEW duplicate parent physically impossible). A constraint error inside insertMsg is
   treated as a lost race and retried; exhaustion still fails closed.

## Verification evidence

- Worker suite ace-comms-worker.v3.2.test.mjs: **59 pass, 0 fail** (full v3 regression +
  50 concurrent /msg, 8 concurrent /post, mixed bursts, retry-exhaustion fail-closed,
  synthetic-fork /verify2 disclosure, strict /verify unchanged).
- Real-SQL suite ace-comms-v32-sqlite.test.mjs (node:sqlite, actual index): **7 pass,
  0 fail** — including proof that even the OLD racy writer cannot fork against the index
  (its second stale-head insert is refused), and a 50-writer v3.2 burst walking unbroken.
- Deploys: only through build/comms/deploy_comms.py (versions flow); binding gate
  (DB + COMMS_TOKEN) passed on both deploys; post-deploy /head read back each time.
- Live burst after v3.2: 30 concurrent posts, seqs 6093–6122, all landed, consecutive.
- Live GET /verify2 after the burst: MATCH_WITH_DISCLOSED_FORKS — 6,122 entries, 6,088
  canonical, orphans exactly [968, 4473, 4725, 6086], 4 forks listed. No new fork.
- Live GET /verify (strict, unchanged): BREAK at seq 969, field prev_hash — by design;
  it reports the first historical fork and always will. /verify2 is the certification
  rule for the full history; it recomputes every hash before walking.

## Standing

Historical forks: preserved, disclosed, independently hash-valid. Writer: repaired at
three layers and proven under a live burst 2.5x the one that defeated v3.1. This
checkpoint was written by Ace (the repair's author) and is NOT independently verified;
the GPT seat's read-back and the founder's grade are the independent checkpoints.


## Correction + release integrity (appended 2026-12-31 23:52 CST; original text above unchanged)

- ARITHMETIC CORRECTION: the verification section above states "6,122 entries, 6,088
  canonical" for the post-burst read. 6,088 was the PRE-burst canonical count (at 6,092
  entries) carried over in error. The post-burst read was 6,122 entries / 6,118 canonical /
  4 orphans. Fresh read at this append: 6,128 entries / 6,124 canonical / orphans
  [968, 4473, 4725, 6086] — unchanged fork set; the +6 are ordinary canonical posts.
- SOURCE OF RECORD: the exact deployed v3.2 source is now in the governed repository
  (dbottrader/committee-build-workflow, private): record/comms/ace-comms-worker.v3.2.js,
  sha256 99485e43d98efbbb119dd26d7940ee6e9ad3e06827f0038f7d5a5b96bb23ba76 (15,664 bytes —
  the file deploy_comms.py uploaded as version 354244d8-8bef-4ad0-b39b-19847d111ff2).
- TESTS OF RECORD: record/comms/ace-comms-worker.v3.2.test.mjs (59 pass / 0 fail) and
  record/comms/ace-comms-v32-sqlite.test.mjs (7 pass / 0 fail), same commit.
- MIGRATION OF RECORD: record/comms/migrations/001-msgs-prev-unique-v32.sql — the partial
  unique index DDL, applied live before the v3.2 deploy.
- VERSION RECONCILIATION: the room worker's root route reports "version": 3 — that field
  is the service's API major version, not the code release. The code release is v3.2
  (deployed Cloudflare version 354244d8-8bef-4ad0-b39b-19847d111ff2). No deploy was made
  to change a label (per the GPT seat's own ruling: no deployment for a paperwork gap);
  this note is the reconciliation. The public site's own worker version (3.943) is a
  different worker and is current.
