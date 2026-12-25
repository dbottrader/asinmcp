#!/usr/bin/env python3
"""Local tests for verify_house_attestation.py. Test keys only; nothing is submitted."""
import hashlib, json, os, subprocess, sys, tempfile
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
Q = os.path.dirname(HERE)
sys.path.insert(0, Q)
import verify_quest001 as v

VER = os.path.join(HERE, "verify_house_attestation.py")
manifest_bytes = open(os.path.join(Q, "manifest.json"), "rb").read()
manifest = json.loads(manifest_bytes)
msha = hashlib.sha256(manifest_bytes).hexdigest()
assert msha == "d79d2d5ae94087c89f9d857560133d9b2aaed614c349b60ac08828dbfc1be731"
claim = open(os.path.join(os.path.dirname(Q), "artifacts", "specs", "provenance-index.json"), "rb").read()
ev = v.compute_evidence(claim)
NOW = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)

def env_for(tag, operator):
    seed = hashlib.sha256(tag.encode()).digest()
    return v.build_envelope(seed, manifest, msha, ev, operator, "fm-" + tag, "house-attestation-test", now=NOW)

results = []
def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), "-", name, detail)

def run(envs, keys):
    with tempfile.TemporaryDirectory() as d:
        kp = os.path.join(d, "keys.json")
        json.dump({"keys": keys}, open(kp, "w"))
        paths = []
        for i, e in enumerate(envs):
            p = os.path.join(d, f"e{i}.json")
            json.dump(e, open(p, "w"))
            paths.append(p)
        r = subprocess.run([sys.executable, VER, "--house-keys", kp] + paths, capture_output=True, text=True)
        return r.returncode, json.loads(r.stdout)

house = env_for("test-house-key", "grokace")
house_alias = env_for("test-house-key", "some-other-label")
outsider = env_for("test-outsider-key", "north-star-lab")
listed = [{"label": "test-house", "pubkey": house["pubkey"], "key_id": house["key_id"]}]

rc, out = run([house], listed)
check("test house key listed -> house attestation", rc == 0 and out["results"][0]["tier"] == "house", out["results"][0]["problems"])

rc, out = run([house_alias], listed)
check("house key under another name -> still house", rc == 0 and out["results"][0]["tier"] == "house")

rc, out = run([outsider], listed)
check("valid envelope from unlisted key -> not house", rc == 1 and "pubkey is not a listed house key" in out["results"][0]["problems"])

rc, out = run([house], [])
check("committed empty house-keys list -> nothing verifies as house", rc == 1)

tampered = dict(house); tampered["output"] = dict(house["output"]); tampered["output"]["count"] = 77
rc, out = run([tampered], listed)
check("tampered output rejected", rc == 1)

badsig = dict(house); badsig["envelope_signature"] = "00" * 64
rc, out = run([badsig], listed)
check("bad envelope_signature rejected", rc == 1 and "envelope_signature invalid" in out["results"][0]["problems"])

extra = dict(house); extra["witness_tier"] = "house"
rc, out = run([extra], listed)
check("extra field (self-declared tier) rejected", rc == 1)

wrongm = dict(house); wrongm["manifest_sha256"] = "b" * 64
rc, out = run([wrongm], listed)
check("unknown manifest pin rejected", rc == 1)

committed = json.load(open(os.path.join(HERE, "house-keys.json")))
check("committed house-keys.json is empty and PENDING", committed["keys"] == [] and committed["status"] == "PENDING")

dry = []
for p in ["/workspace/sealkit-v12/run/quest001-envelope-7840b472.json", "/workspace/sealkit-r3-run/fresh/quest001-envelope-ac21f196.json"]:
    if os.path.exists(p):
        dry.append(json.load(open(p)))
if dry:
    rc, out = run(dry, listed)
    check("existing kit dry-run envelopes are not house attestations", rc == 1 and all(not r["house_attestation"] for r in out["results"]),
          [r["operator"] for r in out["results"]])
else:
    print("NOT_RUN - dry-run envelopes not found")

files = sorted(f for f in os.listdir(HERE) if f.startswith("house-") and f.endswith(".json") and f != "house-keys.json")
check("no house attestation envelopes committed (generation NOT_RUN)", files == [], files)

n_fail = sum(1 for _, ok in results if not ok)
print(f"{len(results) - n_fail}/{len(results)} passed")
sys.exit(1 if n_fail else 0)
