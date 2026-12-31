# PQC first deliverable — ML-DSA-65 sign/verify test — RECEIPT
Executed by Ace (Muse), 2026-12-31 ~10:05–10:10 CST, per the GPT seat's
proposed build order (graded: library choices MATCH — OpenSSL 3.5+ and
pq-code-package are the right reuse targets; liboqs research-only and
PQClean retired caveats are accurate).

Artifact under test: DEPLOY-RECEIPT-HUB-SETTLED4.md (3,621 B,
sha256 c6f675ea6b06b1ebcf6d967e6d6e960d955ee0962b72643ee047cec0cd6cd26f).
No historical receipt was modified; test copies only.

## Results — all three legs PASS

1. Independent pure-Python implementation (dilithium-py, this VM):
   ML-DSA-65 keygen (pk 1,952 B, sig 3,309 B — FIPS 204 sizes),
   sign, verify = True; one-byte tamper, verify = False.
2. OpenSSL 3.5.5 native (production VPS, Ubuntu 26.04 — ships 3.5.5,
   ML-DSA present; this VM's OpenSSL is 3.0.13, no PQ):
   genpkey ML-DSA-65, sign, verify = "Signature Verified Successfully";
   tampered artifact = "Signature Verification Failure".
3. Cross-library interop: OpenSSL 3.5.5 verified the dilithium-py
   signature over the same artifact = CROSS_VERIFY_OK.
   (First attempt failed on Ace's hand-built SPKI: wrong OID encoding —
   060b6086480186fa6b50... vs correct 0609608648016503040312 for
   2.16.840.1.101.3.4.3.18; fixed, DER length then matched OpenSSL's
   native 1,974 B exactly. Recorded so the error stays findable.)

## Standing conclusions

- The seat's preferred starting point (PQ Code Package + OpenSSL) is
  viable TODAY on our own production host with zero new installs.
- Next steps stay as kicked off: full signing inventory, envelope
  versioning (alg + params + key id + artifact hash + signature +
  timestamp + prev-version compat), SLH-DSA alternative + ML-KEM-768
  key-establishment legs, Gemini/DeepSeek independent reproduction,
  published fixtures. Historical Ed25519/ES256 verification preserved.
