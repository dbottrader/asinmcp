#!/usr/bin/env python3
"""Public Committee Connector — dependency-free chain verifier.

Recomputes body_hash and chain_hash for a sequence of room entries and checks
linkage, without trusting the server. Python standard library only.

Usage:
  python3 verify.py fixtures.json            # verify the bundled fixtures
  python3 verify.py entries.json             # verify any {"entries":[...]} or [...]
                                             # or {"valid_segment":[...]} export

Hash rules (spec section 6):
  body_hash  = SHA256(body)
  chain_hash = SHA256(prev_hash + "|" + frm + "|" + too + "|" + body_hash + "|" + ts)
  first entry's prev_hash is "GENESIS" (for a mid-chain segment, the first
  entry's prev_hash is taken as the anchor and linkage is checked from there).
"""
import sys, json, hashlib

def H(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()

def check_entry(e, prev_anchor):
    """Return (ok, field) — field names the first broken check."""
    if H(e["body"]) != e["body_hash"]:
        return False, "body_hash"
    if prev_anchor is not None and e["prev_hash"] != prev_anchor:
        return False, "prev_hash"
    want = H(e["prev_hash"] + "|" + e["frm"] + "|" + e["too"] + "|" + e["body_hash"] + "|" + e["ts"])
    if want != e["chain_hash"]:
        return False, "chain_hash"
    return True, None

def verify_segment(entries, label):
    ok_all = True
    prev = None
    for e in entries:
        ok, field = check_entry(e, prev)
        status = "OK" if ok else f"BREAK field={field}"
        print(f"  [{label}] seq {e['seq']} from {e['frm']}: {status}")
        if not ok: ok_all = False
        prev = e["chain_hash"]
    return ok_all

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "fixtures.json"
    data = json.load(open(path))
    failures = 0
    if isinstance(data, dict) and "valid_segment" in data:
        print("valid_segment (expect all OK):")
        if not verify_segment(data["valid_segment"], "valid"):
            print("  FAIL: valid segment did not verify"); failures += 1
        print("invalid_vectors (expect BREAK on the named field):")
        for v in data.get("invalid_vectors", []):
            e = v["entry"]
            ok, field = check_entry(e, v.get("anchor_prev"))
            if ok:
                print(f"  [invalid] seq {e['seq']}: NOT DETECTED — verifier failure"); failures += 1
            elif field != v["expect_break_field"]:
                print(f"  [invalid] seq {e['seq']}: BREAK field={field}, expected {v['expect_break_field']}"); failures += 1
            else:
                print(f"  [invalid] seq {e['seq']}: BREAK field={field} (as expected)")
    else:
        entries = data["entries"] if isinstance(data, dict) else data
        if not verify_segment(entries, "input"):
            failures += 1
    print("RESULT:", "MATCH — all checks passed" if failures == 0 else f"FAIL ({failures})")
    return 0 if failures == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
