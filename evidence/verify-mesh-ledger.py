#!/usr/bin/env python3
"""Independent verifier for the ASIN-HHC agent mesh ledger export.

Consumes the dated export (default: ledger-export-2026-12-31.json) and
recomputes the full hash chain using the mesh service's pinned
canonicalization (canon_v1, mesh_v02.py):

  canon_v1(obj) = json.dumps(obj, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=True).encode("utf-8")
  entry hash    = sha256(canon_v1({ts, actor, kind, payload, prev_hash}))
                  where payload enters as its stored STRING form:
                  json.dumps(payload_object, sort_keys=True) at append time.

Entries carry a canon tag. "v1" entries are hash-recomputed. Legacy
"v0-compat" entries (the first 15) predate canon_v1 and are verified by
linkage only — the same rule the service's own chain verifier applies.

Usage: python3 verify-mesh-ledger.py [path-to-export.json]
Exit 0 and prints MATCH when linkage has 0 breaks, every v1 hash
recomputes, and the recomputed head equals the export's head_hash.
"""
import hashlib
import json
import sys


def canon_v1(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "ledger-export-2026-12-31.json"
    with open(path, "rb") as f:
        export = json.load(f)
    rows = export["ledger"]
    prev = "0" * 64
    breaks = []
    v1_ok = v1_bad = legacy = 0
    first_bad = None
    for r in rows:
        if r["prev_hash"] != prev:
            breaks.append(r["seq"])
        if r["canon"] == "v1":
            payload = r["payload"]
            payload_str = payload if isinstance(payload, str) else json.dumps(payload, sort_keys=True)
            body = {"ts": r["ts"], "actor": r["actor"], "kind": r["kind"],
                    "payload": payload_str, "prev_hash": r["prev_hash"]}
            if hashlib.sha256(canon_v1(body)).hexdigest() == r["hash"]:
                v1_ok += 1
            else:
                v1_bad += 1
                if first_bad is None:
                    first_bad = r["seq"]
        else:
            legacy += 1
        prev = r["hash"]
    head_ok = prev == export["head_hash"]
    print(f"entries: {len(rows)}")
    print(f"linkage breaks: {len(breaks)}")
    print(f"v1 hash recompute: {v1_ok} ok, {v1_bad} bad (first bad: {first_bad})")
    print(f"legacy (linkage-only by design): {legacy}")
    print(f"head hash matches export: {head_ok}")
    ok = not breaks and v1_bad == 0 and head_ok
    print("MATCH" if ok else "DIVERGENT")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
