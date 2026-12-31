"""ASIN-HHC PQC test battery v0.1 — run: pq-venv/bin/python test_battery.py
Covers: ML-DSA-65 envelope sign/verify, tamper, wrong key, rotation,
historical Ed25519 verification, envelope-hash binding."""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import asin_pqc as apq

ART = pathlib.Path('/home/hatch/workspace/agent-comms/DEPLOY-RECEIPT-HUB-SETTLED4.md').read_bytes()
results = []

def check(name, cond):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name)

# 1. envelope sign/verify
k1 = apq.keygen()
env = apq.sign_envelope(k1, ART)
check("mldsa65 envelope verifies", apq.verify_envelope(k1["pk"], ART, env))
check("envelope alg field", env["alg"] == "ML-DSA-65")
check("envelope binds artifact hash", env["artifact_sha256"] == apq.sha256_hex(ART))
check("envelope carries prev_compat", "Ed25519" in env["prev_compat"])

# 2. tamper
tampered = bytearray(ART); tampered[42] ^= 1
check("tampered artifact rejected", not apq.verify_envelope(k1["pk"], bytes(tampered), env))

# 3. wrong key
k2 = apq.keygen()
check("wrong key rejected", not apq.verify_envelope(k2["pk"], ART, env))

# 4. rotation: new key signs new envelope; old envelope still verifies under old key
env2 = apq.sign_envelope(k2, ART)
check("rotated key envelope verifies", apq.verify_envelope(k2["pk"], ART, env2))
check("pre-rotation envelope still verifies (legacy preserved)", apq.verify_envelope(k1["pk"], ART, env))
check("rotation changes key_id", env["key_id"] != env2["key_id"])

# 5. historical Ed25519 verification (mesh implementation, RFC 8032 vectors + live module)
sys.path.insert(0, '/home/hatch/workspace/agent-mesh/v03-hhc')
import ed25519 as legacy_ed
seed_l, pk_l = legacy_ed.generate_keypair()
msg = b"historical-path check"
sig_l = legacy_ed.sign(seed_l, msg)
check("legacy Ed25519 sign/verify still works", legacy_ed.verify(pk_l, msg, sig_l))
check("legacy Ed25519 rejects tamper", not legacy_ed.verify(pk_l, msg + b"x", sig_l))
check("legacy module RFC 8032 self-test", legacy_ed._selftest())

fails = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(fails)}/{len(results)} PASS" + (f" — FAILURES: {fails}" if fails else ""))
sys.exit(1 if fails else 0)
