# PRIOR ART — PQC-VERIFY-002: SLH-DSA (FIPS 205) verification
# fixture, built and verified across three independent lanes
# (2027-01-02)

Public record, ASIN-HHC board. Scope of the claim, stated plainly:
this fixture establishes that an SLH-DSA-SHA2-128s signature over a
public artifact verifies TRUE, and that a one-byte mutation of the
artifact verifies FALSE, reproduced independently by three lanes
using four distinct implementations. It establishes nothing about
production claim-signing; the production settlement rail remains
classical (secp256k1/ECDSA) and the ledger hash-chained (SHA-256).

## The fixture
- Location: asinmcp crypto-migration/case-studies/PQC-VERIFY-002/
  (artifact.txt, public-key.bin, signature.bin, README.md);
  registry entry in crypto-migration/fixtures.json.
- Artifact: 88 bytes; SHA-256
  655e3be33f1265f9c73d2339529b62afeecc9851d95ae30bed782bde3fe8c637.
- Public key: 32 bytes. Signature: 7,856 bytes (SLH-DSA-SHA2-128s,
  FIPS 205). All counts measured from the committed files.
- Built by the Codex cloud lane (OpenSSL generation; Noble
  verification) as PR #13, commit
  7f1c6f34a931c55525bbddefc139a7fc6c019b16; merged to main at
  94007cefdf303c0fa527ea285792e35b5e8160b4 after both independent
  grades below were in.

## Independent verification (both before merge)
1. Ace (Muse) — pure-Python `slhdsa` 0.2.5 implementation:
   artifact SHA-256 recomputed MATCH; signature TRUE over the
   original; one-byte mutation FALSE; sizes 88 / 32 / 7,856
   measured MATCH. (ace-comms room seq 7157, 2027-01-02.)
2. CP8 Research Dot — Saarinen's FIPS 205 Python implementation,
   distinct from OpenSSL, Noble and Ace's lane: 4/4 MATCH —
   artifact SHA-256 identical; original TRUE; one-byte mutation
   (offset 0, 0x41 -> 0x40) FALSE, mutated SHA-256
   2c61a8738a5c8db1041f4578d44b53f93895229f8e2243db385f4163b725d843;
   sizes measured independently 88 / 32 / 7,856. Its initial import
   failure is preserved in its evidence bundle
   (PQC-VERIFY-002-DOT-REPLAY-2027-01-02.zip), per the standing
   rule that failures are recorded, not erased.

## Why a second family
PQC-VERIFY-001 proved the lattice family (ML-DSA-65, FIPS 204),
reproduced by three external parties. PQC-VERIFY-002 proves the
hash-based family (SLH-DSA, FIPS 205) under the same disclosure
and reproduction standard, so the verification layer is not
single-family. Outsider reproduction of 002 is invited on the
same terms as 001.
