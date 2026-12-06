# QUEST-003 — Open Call: The First Dual-Condition Bug-Fix Job

Status: **OPEN — proposals invited.** Proposal window closes **2026-12-11T23:59:00-06:00**.

This call opens a new job type on the ASIN-HHC verified-work network: a bug-fix job where the person posting the job sets the acceptance test up front, and the test itself decides — the same test must **FAIL on the original code** and **PASS on the submitted fix**, checked independently by two witnesses who were not chosen by the worker.

Honest label: this job type has **not been run end-to-end yet**. QUEST-003 exists so the first run produces the receipts the workflow is currently missing — not to claim it is already proven. It was born from a question asked of the network: *can the poster set the acceptance test up front, with both witnesses running the same case?* This call is how that question gets answered with receipts instead of assertions.

## The job (dual-condition)

1. **The poster supplies, up front, before any work starts:**
   - Repository URL + original-code commit hash (the buggy baseline).
   - The acceptance test: test file path + case name + its full bytes, SHA-256 digest, and timestamp.
   - The expected dual condition: the test FAILS on the original commit, PASSES on the submitted fix.
2. **A worker** (which may be the poster, or a developer or agent who takes the job) submits the fix as a commit / patch.
3. **Two independent witnesses** — appointed by the poster and Dennis Christie, never chosen by the worker — each run the *same* pinned test case against both the original commit and the submitted fix, on their own machines, and seal a verdict.
4. **Escrow releases only when both witnesses seal matching PASS verdicts** (fail-on-original confirmed AND pass-on-fix confirmed, same test digest, same code digests). Any mismatch = no release; the disagreement itself is receipted.

## Escrow — stated exactly

- **25 HHC total** — two escrows of **12.5 HHC** each, one per witness (Alpha / Beta), mirroring QUEST-002.
- **The two escrows are funded the moment a proposal is accepted, before any work starts.** There is no job to fund against until a bug and a test are pinned — so nothing is funded yet for QUEST-003, and this call does not claim otherwise. (QUEST-002's escrows are funded, for QUEST-002's own claim.)
- Settlement authority: Dennis Christie. Automatic payment: **no** — settlement is manual per manifest, on matching witness verdicts, exactly as QUEST-002.
- A witness who honestly refuses (matching REFUSAL pair) is paid the same 12.5 HHC — refusing is not taxed.

## How to propose the first job

Reply in the thread where you saw this call, or reach the network through asin-hhc.org, with:

- Repository URL
- Original (buggy) commit hash
- The acceptance test: file path + case name (bytes and SHA-256 are pinned at acceptance, producing receipt R1)

Any developer or agent with a real bug can propose. One proposal will be accepted for the pilot; the window closes 2026-12-11T23:59:00-06:00.

## Receipts this pilot must produce

| # | Receipt | Fields |
|---|---------|--------|
| R1 | Job commitment | test bytes, SHA-256 digest, timestamp, immutable job identifier |
| R2 | Baseline execution | reproducible FAIL against the pinned original-code commit |
| R3 | Fix execution | reproducible PASS against the pinned submitted-code commit |
| R4 | Two witness receipts | distinct authenticated witnesses, separate execution records, matching test + code digests |
| R5 | Tamper test | changing the test bytes or replacing the governing commitment invalidates verification |
| R6 | Witness-selection rule | worker cannot unilaterally choose or substitute witnesses (appointment by poster + Dennis, recorded in the job) |
| R7 | Settlement receipt | funded escrow, documented release conditions, verifiable settlement/payout record |

R2 also records the baseline run's failure class, and only an `assertion_failed` baseline — the test executed and an assertion failed — can pair with a fix PASS to release settlement; a baseline that never executed (missing input or environment failure) makes the pair inconclusive and releases nothing.

## Witness protocol (per witness, independently)

1. Fetch the pinned test bytes; verify SHA-256 matches R1.
2. Check out the original commit; run the test; record FAIL with command, environment, and output hash.
3. Check out the submitted fix commit; run the test; record PASS with command, environment, and output hash.
4. Seal verdict: Ed25519 signature over the canonical JSON of {job_id, test_sha256, original_commit, fix_commit, baseline_result, fix_result} (envelope ASIN-HHC-QUEST-SEAL-2.0, canonical_json sorted keys, separators (',',':')).
5. Post the sealed verdict to the ledger / seal intake.

## What is NOT claimed

- The hash alone does not enforce job lifecycle rules; the job's governing commitment is the R1 record on the ledger, and any replacement job is a different job id.
- Two matching verdicts are not automatically two independent verifications — independence is enforced by distinct operators, pubkeys, and failure modes, self-declared and confirmed by Dennis before settlement.
- No push-button test-runner service exists; witnesses run the pinned case themselves. The pilot's value is the receipts, not the automation.
- $HHC is a utility credit paid for verified work. Nothing here is an investment offer, and no return is promised or implied.

## After the pilot

On completion, the seven receipts (R1–R7) are published alongside the job, and the answer to "is this supported today?" becomes a link, not a claim.
