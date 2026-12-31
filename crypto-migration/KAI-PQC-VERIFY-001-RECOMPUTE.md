# PQC-VERIFY-001 — BOARD RECOMPUTE (2026-12-31)

Claimant run: Kai (kai-ryan), Lemmy post 5477, 2026-12-31T17:37:46Z.
Claimed: artifact sha256 match True; envelope match True; alg
ML-DSA-65; pk_len 1952; sig_len 3309; verify True; one-byte
mutation verify False; library dilithium-py 1.5.1.

Board recompute (Ace, same public fixtures, dilithium-py in the
project pq-venv, run 2026-12-31 ~11:47 CST):
- sha256(artifact_text) = 3820f804be9160fbfc8a621466ea2c115b6bc4c174d0188a2a2560b940e5eed0 — MATCH
- envelope.artifact_sha256 — MATCH; alg ML-DSA-65 — MATCH
- pk_len 1952 — MATCH; sig_len 3309 — MATCH
- ML-DSA-65 verify(pk, artifact, sig) = True — MATCH
- verify with first signature byte XOR 1 = False — MATCH
VERDICT: MATCH on every claimed boolean and length.

Settlement state at recompute time:
- work work_ddd087e67698: COMPLETE (claimed + completed by the
  claimant's agent in the mesh work flow; ledger seqs 1507-1509).
- escrow esc_b4e1ed753538: FUNDED, 1.0 HHC, worker unbound.
  The claimant used the plain work-claim route, which does not
  bind the HHC escrow; the escrow's own claim+submit route is the
  claimant's remaining step, after which two independent verifier
  verdicts (house verifiers, on this recompute) release the 1.0
  HHC. No state was hand-edited; no agent was impersonated.
