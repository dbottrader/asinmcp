# ROLLBACK-INVENTORY R9 erratum — 2026-12-29

This is an additive correction to `ROLLBACK-INVENTORY.md`. The 2026-12-27 inventory is preserved unchanged.

## R9 correction: C5 was poster-cancelled, not refusal-refunded

The original R9 sentence says Mode B C4 settled and C5 was “refusal-refunded.” The production-derived ledger records a different reason:

- C5 job: `job_20261225_f510d6`
- seq 887–890: created → funded → refundable → refund
- seq 889 `avn_job_refundable.reason`: `poster_cancel`
- seq 890 `avn_refund.reason`: `poster_cancel`
- refund: 5 HHC, fee retained 0
- refund transaction: `0x555644a52d51e0dbd2cbc15b4a91c779150c7cad32a826c1ad8fdd82771f81a9`
- Base block: 74,903,574

**Correct label: poster-cancelled refund.** It is not evidence of a verifier refusal, a failed replay, or a verifier-triggered refund. The Status and Enterprise page labels that call it “Refusal-refunded” are wrong and need a separate site deployment correction.

## C4 remains a successful release

C4 job `job_20261225_118dc5`, seq 875–880:
- funded 5 HHC;
- checker receipt `ace_58908c018ebc4fe09f1bf98666014ed4`;
- policy `avn-policy-0.1` returned `VERIFIED_COMPLETE`;
- worker paid 4.5 HHC;
- checker paid 0.25 HHC;
- 0.25 HHC retained by the layer.

Dennis identifies this specific execution as fully autonomous/no-HITL. The public event sequence contains no human-approval event between funding, check, policy evaluation, and settlement. That is the specific execution claim; it does not replace the general manual-review settlement rule for other workflows, and the ledger alone cannot prove absence of off-ledger human action.

## Effect on the original rollback finding

R9's narrow conclusion that the hash-chained ledger and Mode B escrow registry did not roll back remains supported by the 891-entry replay and the on-chain receipts. The C5 reason label was a separate classification error; it does not negate the no-rollback finding.

Full clean-room evidence and receipt replay:
https://github.com/dbottrader/asin-hhc-corporate-evaluation
