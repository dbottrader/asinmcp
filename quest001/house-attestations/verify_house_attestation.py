#!/usr/bin/env python3
"""Verify Quest 001 house attestations (Option B, off the server).

Offline only. Never contacts seal-drop and never submits anything.
Usage: verify_house_attestation.py [--house-keys PATH] ENVELOPE.json [...]
Exit 0 only if every envelope is a valid house attestation.
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
QUEST = os.path.dirname(HERE)
sys.path.insert(0, QUEST)
import verify_quest001 as v  # noqa: E402  reference validator (same checks as kit self_verify)

ALL_FIELDS = set(v.SIGNED_FIELDS) | {"signature", "envelope_signature"}
ACCEPTED_MANIFESTS = {
    "422f2c7b26708a5e398491d3ce7d1ec9624a1c378909e541db60725edbd561aa": "manifest v2 (live; pinned by kit v1.2.0)",
    "d79d2d5ae94087c89f9d857560133d9b2aaed614c349b60ac08828dbfc1be731": "manifest v3 (prepped, not registered)",
}


def load_house_keys(path):
    doc = json.load(open(path, encoding="utf-8"))
    out = {}
    for k in doc.get("keys", []):
        pk = k.get("pubkey") if isinstance(k, dict) else k
        if isinstance(pk, str) and len(pk) == 64 and all(c in "0123456789abcdef" for c in pk):
            out[pk] = k.get("label") if isinstance(k, dict) else None
    return out


def verify_one(path, house):
    problems = []
    raw = open(path, "rb").read()
    try:
        env = json.loads(raw)
    except ValueError:
        return {"file": path, "house_attestation": False, "problems": ["not JSON"]}
    if not isinstance(env, dict):
        return {"file": path, "house_attestation": False, "problems": ["envelope is not an object"]}
    keys = set(env)
    if keys != ALL_FIELDS:
        extra = sorted(keys - ALL_FIELDS)
        missing = sorted(ALL_FIELDS - keys)
        problems.append(f"envelope must have exactly the 17 keys (extra={extra}, missing={missing})")
    if env.get("schema") != v.ENVELOPE_SCHEMA:
        problems.append("schema must be " + v.ENVELOPE_SCHEMA)
    if env.get("quest_id") != "QUEST-001":
        problems.append("quest_id must be QUEST-001")
    problems.extend(v.check_envelope(env))
    msha = env.get("manifest_sha256")
    if msha not in ACCEPTED_MANIFESTS:
        problems.append("manifest_sha256 is not an accepted Quest 001 manifest pin")
    pk = env.get("pubkey")
    is_house_key = isinstance(pk, str) and pk in house
    if not is_house_key:
        problems.append("pubkey is not a listed house key")
    return {
        "file": path,
        "file_sha256": hashlib.sha256(raw).hexdigest(),
        "operator": env.get("operator"),
        "pubkey": pk,
        "key_id": env.get("key_id"),
        "manifest": ACCEPTED_MANIFESTS.get(msha),
        "sealed_output": env.get("sealed_output"),
        "tier": "house" if is_house_key and not problems else None,
        "house_label": house.get(pk) if is_house_key else None,
        "counts_toward_quorum": False,
        "hhc": 0,
        "house_attestation": not problems,
        "problems": problems,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--house-keys", default=os.path.join(HERE, "house-keys.json"))
    ap.add_argument("envelopes", nargs="+")
    a = ap.parse_args(argv)
    house = load_house_keys(a.house_keys)
    results = [verify_one(p, house) for p in a.envelopes]
    print(json.dumps({"house_keys_listed": len(house), "results": results}, indent=2))
    return 0 if all(r["house_attestation"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
