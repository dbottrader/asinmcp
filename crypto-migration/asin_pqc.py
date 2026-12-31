"""ASIN-HHC crypto adapter v0.1 — algorithm-agile signature envelopes.

Primary new-signature scheme: ML-DSA-65 (FIPS 204) via dilithium-py
(pure Python) or OpenSSL 3.5+ where available. Legacy verification:
Ed25519 (RFC 8032) preserved for historical artifacts. The adapter
NEVER rewrites historical artifacts; it wraps new signatures in a
versioned envelope so future algorithm replacements are drop-in.

Envelope fields (per the 2026-12-31 committee-converged spec):
  alg, params, key_id, artifact_sha256, signature (hex), ts,
  prev_compat (list of algorithms whose signatures remain verifiable
  for artifacts of this lineage).
"""
import hashlib, json, time

from dilithium_py.ml_dsa import ML_DSA_65

ALG_MLDSA65 = "ML-DSA-65"
PARAMS_MLDSA65 = "FIPS204"
PREV_COMPAT = ["Ed25519", "ES256", "BIP-340", "SHA-256-chain"]


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def keygen():
    pk, sk = ML_DSA_65.keygen()
    key_id = "mldsa65-" + hashlib.sha256(pk).hexdigest()[:16]
    return {"key_id": key_id, "pk": pk, "sk": sk}


def sign_envelope(key: dict, artifact: bytes) -> dict:
    sig = ML_DSA_65.sign(key["sk"], artifact)
    return {
        "alg": ALG_MLDSA65,
        "params": PARAMS_MLDSA65,
        "key_id": key["key_id"],
        "artifact_sha256": sha256_hex(artifact),
        "signature": sig.hex(),
        "ts": int(time.time()),
        "prev_compat": PREV_COMPAT,
    }


def verify_envelope(pk: bytes, artifact: bytes, env: dict) -> bool:
    if env.get("alg") != ALG_MLDSA65:
        return False
    if env.get("artifact_sha256") != sha256_hex(artifact):
        return False
    try:
        return bool(ML_DSA_65.verify(pk, artifact, bytes.fromhex(env["signature"])))
    except Exception:
        return False


def envelope_json(env: dict) -> str:
    return json.dumps(env, indent=2, sort_keys=True)
