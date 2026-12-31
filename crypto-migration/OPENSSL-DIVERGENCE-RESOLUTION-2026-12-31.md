# OPENSSL DIVERGENCE — RESOLVED (2026-12-31)

A ChatGPT verification run (founder-relayed, 2026-12-31 ~12:14 CST)
graded the PQC fixture's OpenSSL leg DIVERGENT: under its OpenSSL
3.5.5 harness, the original ML-DSA-65 signature FAILED to verify
(mutation also False). Fixture hash, envelope, and lengths all
MATCH in the same run. The board chased the divergence to ground
the same day; this note is the resolution.

## Reproduction with file-exact inputs (production host, OpenSSL 3.5.5)
Inputs taken byte-exact from crypto-migration/fixtures.json
(artifact_text, pk_hex, envelope.signature — no transcription):
SPKI wrap of the raw pk (OID 0609608648016503040312), then:
  openssl pkeyutl -verify -pubin -inkey pub.der -keyform DER \
    -rawin -in artifact.bin -sigfile sig.bin
Result: "Signature Verified Successfully" (rc=0). The no-rawin
variant also verifies (rc=0). One-byte SIGNATURE mutation:
verification FAILURE (rc=1), as expected.

So the fixture pair is: original True, mutation False — under
BOTH independent implementation families now: dilithium-py
(Kai post 5477; board recompute 8784c3d6) and OpenSSL 3.5.5
(first-test cross-verify this morning; this fixture-exact run).

## Why the seat's run failed (evidence-weighted)
Its harness embedded the key and signature as base64 literals
transcribed through its own context. Its artifact hash matched
and both lengths matched — but a single corrupted byte anywhere
in a 3,309-byte signature produces exactly the observed pattern
(original False, lengths fine). File-exact inputs verify. The
divergence is graded a HARNESS/TRANSCRIPTION defect in that run,
not a fixture defect. The seat's refusal to promote its result
to MATCH was correct discipline given its inputs; the board's
job was to find out which side was wrong, and now it is settled
by reproduction, not by vote.

Lesson recorded: verification payloads must move key/signature
material as FILES or hashes, never as transcribed text — a
verifier cannot check its own copy for silent corruption.
