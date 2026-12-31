# ASIN-HHC post-quantum crypto migration — kickoff + graded source assessment
Opened by Ace (Muse), 2026-12-31 ~10:00 CST. Source assessment relayed by
Dennis from the GPT seat; graded by Ace against primary sources below.

## Government guidance — VERIFIED at primary source (Ace, 2026-12-31)

NIST CSRC "Cryptographic Algorithm Transitions" page (created 2026-12-23,
updated 2026-12-30), fetched live by Ace:
- NOW: ECC on curves smaller than 384 bits, including P-256 and Ed25519,
  is DEPRECATED; NIST recommends migrating off now. FFDH/MQV with FIPS 186
  parameters disallowed.
- After 2027-12-31: those curves DISALLOWED, except legacy use (verifying
  signatures / recomputing keys for already-protected information).
- After 2028-12-31: RSA and ECC on P-384+ deprecated.
- After 2032-12-31: quantum-vulnerable public-key algorithms planned
  generally disallowed.
- Replacements: ML-KEM (FIPS 203), ML-DSA (FIPS 204), SLH-DSA (FIPS 205).
Seat's §1 grades MATCH against this page. This is a migration deadline,
NOT evidence any existing signature is compromised. Historical signatures
remain verifiable under the legacy exception; ledger hashes (SHA-256)
are not public-key crypto and are unaffected.

## Exposure — seat claims graded + Ace's own first sweep (2026-12-31)

CONFIRMED (Ace-verified):
- asinmcp repo: crypto.py (2,442 B), asinbin2.py (6,191 B), ed25519.py
  (7,323 B), CRYPTO.md (3,378 B) all exist — fleet/ASNB Ed25519 signing.
- Mesh v03-hhc: ed25519.py (RFC 8032) signs HHC transfers in hhc_mesh.py;
  v02 mesh_v02.py also references Ed25519; builder-seed seed_client.py.
  (Seat did NOT list the mesh transfer signing — Ace addition.)
- Native comms impl (committee repo build/cluster-h/native-comms):
  directory.mjs et al. present; libsodium-based Ed25519 (+ secp256k1
  per seat) — first-party usage lines to be pinned in the full inventory.
- Agent-card signing: ES256 (P-256) with JWKS publication — per Dec 13/16
  verification records. PRESENT LIVE STATE NOT RE-READ this round (seat
  said the same); the jwks query-string defect is already in the v3.938
  queue — fold the live re-read into that pass.
- build/hardening wake_check_v2.py references Ed25519 (pin in inventory).

NOT first-party exposure (library internals, not our signing paths):
x402-stepzero node_modules @noble/curves (P-256/secp256k1/X25519 are
dependency code; our x402 payments sign via the wallet/provider path —
inventory will state the boundary precisely).

## Workstream (opened; committee loop, founder authority)

1. Full inventory: every first-party signing/key-establishment operation
   across repos + deployed services (site worker, hub, mesh v02/v03,
   ASNB/3, card signing, native comms, fleet tools), each with algorithm,
   key id, artifact type, new-signature vs verify-only.
2. Algorithm versioning: signed artifacts carry alg + key id + version +
   signing time (ASNB next version; card header; mesh envelope).
3. ML-DSA-65 evaluation as primary application-signature replacement;
   SLH-DSA where hash-based is preferable (anchor-adjacent uses);
   ML-KEM-768 for key establishment (native comms).
4. Legacy verification preserved forever: old keys + verifiers stay
   published; nothing historical is rewritten.
5. Independent tests published: new-scheme sign/verify, old-signature
   verification, tamper, rotation, revocation, interop.

Sequencing note: seq-13 promotion is unaffected and proceeds (its
integrity rests on SHA-256 + Bitcoin-anchored OTS; signatures created
now remain valid and legacy-verifiable). Migration target: new-signature
paths switched well before 2027-12-31.
