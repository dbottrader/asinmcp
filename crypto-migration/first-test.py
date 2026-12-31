import hashlib, json, pathlib
from dilithium_py.ml_dsa import ML_DSA_65
art = pathlib.Path('/home/hatch/workspace/agent-comms/DEPLOY-RECEIPT-HUB-SETTLED4.md').read_bytes()
print("artifact: DEPLOY-RECEIPT-HUB-SETTLED4.md bytes", len(art), "sha256", hashlib.sha256(art).hexdigest())
pk, sk = ML_DSA_65.keygen()
sig = ML_DSA_65.sign(sk, art)
print("ML-DSA-65 pk bytes", len(pk), "sig bytes", len(sig))
print("verify(original):", ML_DSA_65.verify(pk, art, sig))
tampered = bytearray(art); tampered[100] ^= 1
print("verify(tampered):", ML_DSA_65.verify(pk, bytes(tampered), sig))
out = pathlib.Path('/home/hatch/workspace/build/crypto-migration/first-test-keys.json')
out.write_text(json.dumps({"pk_hex": pk.hex(), "sig_hex": sig.hex(), "artifact_sha256": hashlib.sha256(art).hexdigest()}))
print("keys+sig saved for cross-check")
