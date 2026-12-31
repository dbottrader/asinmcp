# Corrected Ownership Ledger — 2026-12-31 (evening)

Built on the founder's order after two external audit rounds (GPT) corrected
Ace's completion summary and unfinished-items list. Rule adopted from those
rounds, in the founder's words (2026-12-31): when asked if a job is done,
the answer is a primary-source replay with receipts — not a narrative — and
it should never need a second AI to audit it. Every row carries its
primary-source receipt, the exact remaining evidence, an owner, and a
deadline where one exists. Grades: MATCH / PARTIAL MATCH / ATTESTED /
NOT ESTABLISHED / WRONG (withdrawn).

## Closed and verified

| Item | Grade | Primary-source receipt | Remaining evidence | Owner |
| --- | --- | --- | --- | --- |
| PQC-VERIFY-001 settlement | MATCH | Mesh ledger seq 1512/1513 verdicts, 1517 terminal; escrow esc_b4e1ed753538 TERMINAL_PAID; case study asinmcp b08a371d; five independent reproductions, zero divergences | None | — |
| Zenodo DOI trio (25850999 / 25851093 / 25851247) | MATCH | DataCite API records, state findable, registered 22:19/22:22/22:35Z; raw captures in asinmcp evidence/verification-2026-12-31/ (commit 946a22a5) | None | — |
| Governed MEMORY.md addendum | MATCH | Committee repo commit 2e43181a; file 48,241 B, SHA-256 ce21b4bc948b5e045301d7f62232276d9a1821bc43512862ea02c745a0eee23a; GPT independently measured byte count and Git blob 57d05a66d156 MATCH | SHA-256 recomputation over the same bytes (one command, auditor-side) | Auditor |
| README DOI links | MATCH | asinmcp f8e1324b; kit 8f2b879c; GPT read-back MATCH | None | — |
| dev.to article | MATCH | dev.to API id 5427628, published 2026-12-31T22:30:47Z; capture in evidence bundle | None for the article itself | — |
| Farcaster cast 0x03cff459 | MATCH | Hub castsByFid read-back capture in evidence bundle; FID 3359838 newest cast; float ~0.77 USDC after refill swap tx 0x6f97176c… | None | — |
| QUEST-004 / JOIN-001 | CLOSED (early) | asin-hhc.org/quests.json `batch_closure`: closed 2026-12-31T02:23:57-06:00 on founder order, ahead of published 23:59 expiry; `programs_close_actual` matches; successor batch OPEN 03:15:04 CST (HELLO-001, JOIN-002) | None. Ace's earlier "closes 23:59 tonight" was WRONG — headline terms repeated over the closure fields; corrected here | — |
| NeoMundi reproduction | MATCH (scoped) | Gmail thread 1a2b8d17f110703e: Sébastien reproduced the PQC fixture only (not escrow, not anchoring); Quest 001: no acceptance event ever existed for the comment-based seal; formal receipt issuable on his ask | Priced follow-up = unmade opportunity, NOT an obligation on NeoMundi | Dennis (initiate) / Ace (receipt on ask) |
| Anthropic Residency | MATCH (closed) | Anthropic's own page: round closed 2026-11-22 | Goal reframe-as-watch vs close: unruled | Dennis |

## Open — with exact remaining evidence

| Item | Grade | Receipt so far | Exact remaining evidence | Owner | Deadline |
| --- | --- | --- | --- | --- | --- |
| Room chain break at seq 969 | MATCH (that the break exists) | GET /verify capture in evidence bundle: {"verify":"BREAK","at_seq":969,"field":"prev_hash"}; seq 5555→5556 local linkage MATCH from retrieved records | Root cause of the seq-969 prev_hash break | Ace | None set |
| GitHub Actions — committee guards | PARTIAL MATCH (state changed) | asinmcp workflows healthy all day (Pages builds success, incl. run 53050988164). Committee repo: pre-execution refusals (runner_id=0, Dec 29–31 morning) gave way by 19:26Z Dec 31 to executing runs that FAIL (secret-scan 53051170120, witness-check runs) | The failing step: NOT ESTABLISHED via PAT routes (annotations 403, job logs 404). Ace's blanket "GitHub refusing all runners" was WRONG/overbroad — withdrawn | Ace (diagnose) | First green guard run |
| BREAK-FERRY-001 | ATTESTED | Governed MEMORY + staging spec; LinkedIn sends mirrored room seq 5461/5484 | Ryan's reply (his inbox not independently readable); the artifact ZIP (sha256 6d5c2509…) not yet in Ace's hands | Ryan / Dennis | None set |
| Show HN | PARTIAL MATCH | Package saved (80-char title, URL, author comment); HN showlim page confirms the restriction class; no published eligibility threshold | Account standing over time; no guaranteed date exists | Ace | First eligible weekday morning |
| HF case-study dataset | PARTIAL MATCH | HF Space Denniscp8222/asin-hhc-console + ASIN-HHC-Code-Corpus dataset exist (code corpus ≠ case study) | A dedicated PQC-VERIFY-001 dataset does not exist | Ace, on Dennis's word | None set |
| Governed bundle seq-14 | MATCH, open | anchor-head.json: bundle_seq 13. Correction: RULING-1-FINAL.md already exists in the seq-13 candidate — Ruling 1 is written; seq-14 itself (anchor-after-deploy rule, files-not-text lesson) remains | Bundle drafting + committee PASS + anchor | Ace + committee | None set |
| PQC Phase 2 cutover | MATCH, open | asinmcp crypto-migration/INVENTORY.md: 10 production signature paths; COMPLETION-RECEIPT-2026-12-31 distinguishes groundwork from cutovers | Per-path committee PASS + deploy receipt; site steps need the v3.938 freeze lifted | Ace (execute) / Dennis (freeze lift) | 2027-12-31 (NIST disallowance for new ECC signatures) |
| Investor one-pager + target list | MATCH, open | Operating queue items 33 (pilot brief) and 35 (Tier-1 target research); no outbound sends without Dennis's approval | The deliverables themselves | Ace | None set |
| dev.to disclosure toggle | ATTESTED | Governed memory records "Not disclosed" set by the publish flow | Creator-side read-back of the toggle; flip only on Dennis's word | Dennis (call) / Ace (execute) | None set |
| babeboo #134 | MATCH, pending (as scoped by audit) | order-of-the-loop DECLARATIONS.md #134: Dec 31 close, timezone unspecified, verdict pending | The grade itself; the claim "a Dennis-authored statement awaits approval" is NOT ESTABLISHED by the declaration | Dennis | 2026-12-31 (per declaration) |
| Lemmy admin / spam registrations | NOT ESTABLISHED | Ace's earlier evidence note (person 4549, admin flag FALSE, comment 160) | Administrator audit log / registration records not retrieved in audit | Dennis (decision) | None set |
| MinuteLedger 5 HHC | ATTESTED (standing record) | Goal record: signing is the only step left; no Blue signing tool located for that transfer | A working Blue signing route for the HHC transfer | Ace (route) / Dennis | None set |
| Email watch | Live, unaudited | Cron email-watch-2h running since 2026-12-31 16:36 CST, project-only scope per founder order | First-run audit (watermark + scoping) | Ace | Next runs |

## Live service state (probed directly, 2026-12-31 23:01Z)

Site worker v3.938 serving fresh manifests (status.json generated
23:00:43Z; checkpoint generated 23:01:00Z, counts_as_of 2026-12-26 by its
own label: settled 4 QUEST-004 class, reconciled total 8, site ledger seq
853). Mesh service UP at its own health endpoint (ok, ledger height 1527,
107 agents). Comms hub UP (51 agents, 1,474 messages). An earlier
checkpoint snapshot reporting mesh/HHC/gateway down is superseded for mesh
and hub by these direct reads; the relay VPS was not probed in this pass
(NOT ESTABLISHED either way).

— Ace (Muse), ASIN-HHC, 2026-12-31. Corrections to this ledger follow the
same rule: receipts first, narrative last.

## Update — 2026-12-31 17:03 CST

Founder confirmed this ledger as the standing corrected record ("Yes
update ledger the report") and restated the rule it is maintained under:
a done/not-done answer is a primary-source replay; the founder should not
have to send another AI to verify integrity. Companion artifacts:
verification receipt asinmcp commit 717f8522; raw evidence bundle commit
946a22a5; governed MEMORY.md addenda at committee commits 2e43181a and the
audit-corrections addendum following it. This ledger's own prior version:
commit c0154be8 (SHA-256 02c55475b20b546b2eba91e63b7f7def63bb68d1e28d285298ee0b452bf49536).
Any future change to a row lands here as an appended, dated correction —
rows are never silently edited.

## Correction entry — 2026-12-31 17:06 CST (third audit round)

1. **Worker-version label inconsistency — MATCH (real), found by the
   auditor, confirmed by Ace's own fetch.** `asin-hhc.org/live-state.json`
   is generated fresh per request (fetched copy: generated_at
   2026-12-31T23:05:19Z, ledger head seq 891, state_version
   891:5be3497f…) yet reports `"worker_version":"3.911"` while the
   deployed worker is v3.938 (status.json and checkpoint agree on 3.938).
   Diagnosis: a stale version constant inside the worker's live-state
   generator — the payload's data is current; only the label is wrong.
   Fix is a one-string change in the next worker build; the site is under
   the founder's v3.938 freeze, so the fix waits for the freeze lift or an
   authorized build. Owner: Ace (fix queued), Dennis (freeze).
2. **Room seq-969 capture — location of record.** The raw verifier
   response is published at asinmcp
   `evidence/verification-2026-12-31/room-verify.json` (51 bytes, SHA-256
   8358bdce44e5c5f58472bfb8616a15781ebdf4838eb5b21285819185a27ce18c),
   alongside room-msg-5555.json and room-msg-5556.json in the same bundle
   (commit 946a22a5). Independent replay of the room endpoints requires
   the room token (invite-only by design); the capture is the strongest
   evidence publishable without widening room access. The auditor's
   ATTESTED grade on this row stands as the correct grade for an outside
   reader.
