import json, pathlib, sys
sys.path.insert(0, '.')
import asin_pqc as apq
# Deterministic fixture: fixed artifact text; fresh fixture keypair (PUBLIC fixture key, published deliberately for seat reproduction)
art = b"ASIN-HHC PQC FIXTURE v1\nArtifact: DEPLOY-RECEIPT-HUB-SETTLED4.md sha256 c6f675ea6b06b1ebcf6d967e6d6e960d955ee0962b72643ee047cec0cd6cd26f\nPurpose: independent ML-DSA-65 verification fixture. Verify: envelope.artifact_sha256 == sha256(artifact); ML-DSA-65 verify(pk, artifact, sig) == True; one-byte mutation == False.\n"
k = apq.keygen()
env = apq.sign_envelope(k, art)
fx = {"fixture": "asin-hhc-pqc-v1", "artifact_text": art.decode(), "artifact_sha256": apq.sha256_hex(art),
      "pk_hex": k["pk"].hex(), "envelope": env,
      "expected": {"verify_original": True, "verify_one_byte_mutation": False}}
registry = pathlib.Path("fixtures.json")
if registry.exists():
    fx = {**json.loads(registry.read_text()), **fx}
pathlib.Path("fixtures.json").write_text(json.dumps(fx, indent=2))
print("fixtures.json written; key_id", env["key_id"], "| artifact_sha256", fx["artifact_sha256"][:16])
