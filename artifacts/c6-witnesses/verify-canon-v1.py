#!/usr/bin/env python3
"""Standalone verifier for the ASIN-HHC mesh ledger (canon v1).

Witness 1 for the asinhhc C6 filing (arc-open-governance/
agent-consequence-challenge, issue #6): the mesh verifier logic, extracted
from the mesh runtime (v02/mesh_v02.py: canon_v1 + verify_chain) into a
single stdlib-only file so any stranger can recompute the ledger's hashes
from the published snapshot alone. See CANON-V1.md for the prose spec.

Usage:
    python3 verify-canon-v1.py <snapshot.json> [--mesh-only]

The snapshot is a JSON array of ledger entries (or an object with an
"entries" array), each entry carrying:
    seq, ts, actor, kind, payload (string), prev_hash, hash, canon

Verification, exactly as the mesh runtime's verify_chain performs it:
  * Entries are walked in seq order. The first entry's prev_hash must be
    64 zero characters; every later entry's prev_hash must equal the
    previous entry's stored hash (linkage, checked for EVERY entry).
  * For entries with canon == "v1", the entry hash is recomputed:
        hash = sha256_hex(canon_v1({ts, actor, kind, payload, prev_hash}))
    where the payload is the stored payload STRING, verbatim, and
        canon_v1(obj) = json.dumps(obj, sort_keys=True,
                        separators=(",", ":"), ensure_ascii=True
                        ).encode("utf-8")
  * Entries with canon != "v1" (the "v0-compat" legacy segment, seq 1-15)
    predate the pinned canon. The mesh runtime does NOT recompute their
    hashes under v1; it checks their linkage only. That disclosed limit is
    preserved in the primary verdict below.

Disclosed extension (on by default, off with --mesh-only): the legacy
segment's own construction is also public (see CANON-V1.md), so this
verifier additionally recomputes legacy hashes under the v0-compat rule:
    hash = sha256_hex(json.dumps({ts, actor, kind, payload, prev_hash},
                      sort_keys=True).encode("utf-8"))   # default separators
The extension verdict is reported separately and never merged into the
primary (mesh-semantics) verdict.

Exit code: 0 iff the primary verdict passes and, when enabled, the
extension verdict passes. 1 otherwise.
"""

import hashlib
import json
import sys

ZERO_HASH = "0" * 64


def canon_v1(obj):
    """Canonical bytes v1: JSON, sorted keys, no whitespace, UTF-8,
    ASCII-escaped. Byte-for-byte the mesh runtime's construction."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")


def sha_hex(b):
    return hashlib.sha256(b).hexdigest()


def hash_body(entry):
    """The exact five fields that enter an entry hash, in the mesh's
    construction. payload is the stored string, never re-serialized."""
    return {"ts": entry["ts"], "actor": entry["actor"], "kind": entry["kind"],
            "payload": entry["payload"], "prev_hash": entry["prev_hash"]}


def v1_hash(entry):
    return sha_hex(canon_v1(hash_body(entry)))


def v0_compat_hash(entry):
    return sha_hex(json.dumps(hash_body(entry), sort_keys=True).encode("utf-8"))


def self_test():
    """Byte-level known-answer checks for the canonicalization itself.
    The expected values are canonical byte strings, checkable by eye."""
    cases = [
        ({"b": 2, "a": 1}, b'{"a":1,"b":2}'),
        ({"z": [3, 2, 1], "a": {"y": "x"}}, b'{"a":{"y":"x"},"z":[3,2,1]}'),
        ({"k": "caf\u00e9"}, b'{"k":"caf\\u00e9"}'),
    ]
    for obj, expect in cases:
        if canon_v1(obj) != expect:
            return False
    return True


def load_entries(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    entries = data["entries"] if isinstance(data, dict) else data
    return sorted(entries, key=lambda e: e["seq"])


def verify(entries, check_legacy_recompute=True):
    """Returns a report dict. Mirrors the mesh runtime's verify_chain for
    the primary verdict; the v0-compat recompute is tracked separately."""
    prev = ZERO_HASH
    height = 0
    v1_entries = 0
    legacy_entries = 0
    primary_fail_seq = None
    primary_fail_kind = None
    legacy_recompute_fails = []
    seqs_contiguous = True
    expect_seq = 1

    for e in entries:
        height = e["seq"]
        if e["seq"] != expect_seq:
            seqs_contiguous = False
        expect_seq = e["seq"] + 1

        if primary_fail_seq is None and e["prev_hash"] != prev:
            primary_fail_seq, primary_fail_kind = e["seq"], "linkage"

        if e.get("canon") == "v1":
            if primary_fail_seq is None and v1_hash(e) != e["hash"]:
                primary_fail_seq, primary_fail_kind = e["seq"], "canon-v1 hash"
            v1_entries += 1
        else:
            legacy_entries += 1
            if check_legacy_recompute and v0_compat_hash(e) != e["hash"]:
                legacy_recompute_fails.append(e["seq"])

        prev = e["hash"]

    return {
        "height": height,
        "entries": len(entries),
        "v1_entries": v1_entries,
        "legacy_entries": legacy_entries,
        "seqs_contiguous": seqs_contiguous,
        "primary_ok": primary_fail_seq is None,
        "primary_fail_seq": primary_fail_seq,
        "primary_fail_kind": primary_fail_kind,
        "legacy_recompute_fails": legacy_recompute_fails,
        "head_hash": entries[-1]["hash"] if entries else ZERO_HASH,
    }


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    mesh_only = "--mesh-only" in argv
    if len(args) != 1:
        print("usage: python3 verify-canon-v1.py <snapshot.json> [--mesh-only]")
        return 2
    if not self_test():
        print("FAIL: canonicalization self-test (known-answer bytes) failed")
        return 1

    entries = load_entries(args[0])
    rep = verify(entries, check_legacy_recompute=not mesh_only)

    print(f"entries={rep['entries']} height={rep['height']} "
          f"seqs_contiguous={rep['seqs_contiguous']} head={rep['head_hash']}")
    if rep["primary_ok"]:
        print(f"PRIMARY (mesh verify_chain semantics): PASS - linkage verified "
              f"for every entry; canon-v1 hashes recomputed for "
              f"{rep['v1_entries']} v1 entries; {rep['legacy_entries']} "
              f"legacy (v0-compat) entries linkage-checked only, as the "
              f"mesh runtime does")
    else:
        print(f"PRIMARY (mesh verify_chain semantics): FAIL at seq "
              f"{rep['primary_fail_seq']} ({rep['primary_fail_kind']} mismatch)")

    ext_ok = True
    if not mesh_only:
        if rep["legacy_recompute_fails"]:
            ext_ok = False
            print(f"EXTENSION (disclosed v0-compat recompute): FAIL - legacy "
                  f"hash mismatch at seq {rep['legacy_recompute_fails']}")
        else:
            print(f"EXTENSION (disclosed v0-compat recompute): PASS - "
                  f"{rep['legacy_entries']}/{rep['legacy_entries']} legacy "
                  f"hashes recompute under the published v0-compat rule")

    ok = rep["primary_ok"] and ext_ok and rep["seqs_contiguous"]
    print("VERDICT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
