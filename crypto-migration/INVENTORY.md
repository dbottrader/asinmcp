# ASIN-HHC cryptographic inventory v1 — 2026-12-31
Compiled by Ace (Muse) from first-party source sweeps (this VM + asinmcp
repo + deployed-service source). Standard: NIST transitions page updated
2026-12-30 — curves <384 bits (incl. P-256, Ed25519) deprecated now,
disallowed for NEW signatures after 2027-12-31; legacy verification
excepted and preserved indefinitely.

## NEW-SIGNATURE paths (migration required before 2027-12-31)

| # | Path | Algorithm today | Location | Replacement |
|---|------|-----------------|----------|-------------|
| 1 | HHC mesh transfers + claims | Ed25519 | agent-mesh/v03-hhc/ed25519.py, hhc_mesh.py | ML-DSA-65 envelope |
| 2 | Mesh v02 identity/messages | Ed25519 | agent-mesh/v02/mesh_v02.py | ML-DSA-65 envelope |
| 3 | Fleet artifact + checkpoint signing | Ed25519 | asinmcp crypto.py, CRYPTO.md | ML-DSA-65 envelope |
| 4 | ASNB v2 file signing | Ed25519 (format REQUIRES it) | asinmcp asinbin2.py | ASNB next version: alg-agile envelope |
| 5 | Agent-card signing | ES256 (P-256), JWKS-published | site worker (card v1.3.13, re-signed v3.913) | ML-DSA-65 JWS alg |
| 6 | Public room posting identity | secp256k1 / BIP-340 Schnorr | site worker /join + /post (in-browser keypair) | ML-DSA-65 identity (browser lib TBD) |
| 7 | Device portal commands | Ed25519 | portal agent (owner's device) | ML-DSA-65 envelope |
| 8 | Native comms directory/channel | Ed25519 + secp256k1 (libsodium) | committee repo build/cluster-h/native-comms | ML-DSA-65 + ML-KEM-768 |
| 9 | Wake/hardening tooling refs | Ed25519 | build/hardening/tools/wake_check_v2.py; bundle manifest signing key (openssl, card-signing lineage) | ML-DSA-65 (OpenSSL 3.5 route) |
| 10 | Builder seed client | Ed25519 | agent-mesh/builder-seed/seed_client.py | ML-DSA-65 envelope |

## VERIFY-ONLY / legacy (preserve forever, no migration)

- All historical Ed25519 signatures (A2A interop packets, settlement
  receipts, ASNB/3 seals — ASNB/3 seal is unkeyed tamper-evidence by
  design and is NOT a signature), ES256 card signatures, BIP-340 room
  registrations. Verifiers and public keys stay published.
- Site ledger + mesh ledger: SHA-256 hash chains — not public-key
  crypto; unchanged.
- Anchor chain: SHA-256 + OpenTimestamps/Bitcoin — unchanged.

## EXTERNAL (not ours to migrate)

- Base/Ethereum account signatures (secp256k1 ECDSA) — chain consensus;
  our exposure is custody-side only.
- Dependency internals (e.g. @noble/curves in x402-stepzero
  node_modules) — library code, not first-party signing paths.

## Key establishment

- Native comms E2EE: X25519 today → ML-KEM-768 (FIPS 203) target.
- TLS/WireGuard (Tailscale): platform-managed, out of scope.

## Migration state (2026-12-31)

- ML-DSA-65: PROVEN (two independent implementations + cross-verified)
  + adapter v0.1 with versioned envelope + 12/12 test battery.
- SLH-DSA-SHA2-128s: PROVEN sign/verify (OpenSSL 3.5.5, production host).
- ML-KEM-768: PROVEN encap/decap, shared secrets match (OpenSSL 3.5.5).
- pq-code-package mldsa-native: built from source; full test suite
  PASS ("All good! ... Everything checks fine!"), test_mldsa65 binary
  produced — third implementation leg verified.
- Production cutover of paths 1–10: PHASE 2 (per-path, committee
  loop, each with its own PASS + deploy receipt), all before
  2027-12-31. Nothing historical is rewritten at any phase.
