#!/usr/bin/env python3
"""GLYPH-PIPE-1.1 test suite: conformance, determinism, rejection, symmetry.

Run: python3 test_glyph_pipe.py  (exits non-zero on any failure)
"""
import math, random, sys
sys.path.insert(0, ".")
from glyph_pipe import run, peak_similarity, GlyphPipeError, FIXTURE

failures = []

def check(name, fn):
    try:
        fn()
        print(f"PASS {name}")
    except Exception as e:
        failures.append(name)
        print(f"FAIL {name}: {e}")

# 1. Conformance: the v1.0 fixture vector must be reproduced exactly.
#    (1.1 changes validation, matching, and the record's runtime field only;
#    stages 2-7 are unchanged, so every v1.0 output value must carry over.)
def conformance():
    rec = run(FIXTURE)
    assert rec["spec"] == "GLYPH-PIPE-1.1", rec["spec"]
    assert rec["input_hash"] == "b677afe1641b8893e403d7129986f36cde6732d82d1f8b70ef94c0f223f7a872"
    assert rec["traversal"] == [2, 0, 1, 3]
    assert rec["durations"] == [976, 1755, 975, 390]
    assert rec["spectrum_threshold"] == 53.798777
    assert rec["peaks"] == [[2, 702.211903], [5, 129.46013], [7, 128.856449],
                            [10, 76.175287], [14, 63.594017]]
    enc = rec["encoding"]
    assert enc["rule_a_radius"] == "1110" and enc["rule_b_turn"] == "000"
    assert enc["rule_c_ring"] == "1100" and enc["bits"] == "11100001100"
    assert enc["bytes_hex"] == "e180"
    assert enc["glyph_hash"] == "0fa991937a15063830649e34a07d6154f1ed0ab33f7ed5b37230dfc539a61f1d"
    assert rec["runtime"]["numpy"] and rec["runtime"]["python"]
check("conformance-fixture", conformance)

# 2. Determinism: two runs produce byte-identical records.
def determinism():
    import json
    a = json.dumps(run(FIXTURE), sort_keys=True)
    b = json.dumps(run(FIXTURE), sort_keys=True)
    assert a == b
check("determinism", determinism)

# 3. Rejection tests: every Section 1 violation raises GlyphPipeError.
BAD = {
    "empty-list": [],
    "not-a-list": {"cx": 0, "cy": 0, "r": 1},
    "zero-radius": [{"cx": 0, "cy": 0, "r": 0}],
    "negative-radius": [{"cx": 0, "cy": 0, "r": -0.5}],
    "missing-key": [{"cx": 0, "cy": 0}],
    "extra-key": [{"cx": 0, "cy": 0, "r": 1, "label": "x"}],
    "nan": [{"cx": float("nan"), "cy": 0, "r": 1}],
    "infinity": [{"cx": 0, "cy": float("inf"), "r": 1}],
    "string-value": [{"cx": "0", "cy": 0, "r": 1}],
    "bool-value": [{"cx": True, "cy": 0, "r": 1}],
    "null-element": [None],
}
def make_rejection(bad):
    def t():
        try:
            run(bad)
        except GlyphPipeError:
            return
        raise AssertionError("input was accepted")
    return t
for name, bad in BAD.items():
    check(f"reject-{name}", make_rejection(bad))

# 4. Matcher symmetry (property test, seeded): sim(A,B) == sim(B,A).
def symmetry():
    rng = random.Random(20261231)
    for _ in range(500):
        A = [[k, 1.0] for k in sorted(rng.sample(range(0, 2049), rng.randint(0, 16)))]
        B = [[k, 1.0] for k in sorted(rng.sample(range(0, 2049), rng.randint(0, 16)))]
        assert peak_similarity(A, B) == peak_similarity(B, A), (A, B)
check("matcher-symmetry-500", symmetry)

# 5. Matcher sanity + the v1.0 counterexample, repaired.
def matcher_sanity():
    A = [[2, 1.0], [5, 1.0], [7, 1.0]]
    B = [[2, 1.0], [3, 1.0], [5, 1.0], [7, 1.0], [9, 1.0], [11, 1.0], [13, 1.0], [15, 1.0]]
    # v1.0 gave 0.375 vs 0.5 depending on argument order; 1.1 must not.
    assert peak_similarity(A, B) == peak_similarity(B, A)
    assert peak_similarity(A, A) == 1.0
    assert peak_similarity([[100, 1.0]], [[900, 1.0]]) == 0.0
    assert peak_similarity([], []) == 1.0
    assert peak_similarity([], A) == 0.0
check("matcher-sanity", matcher_sanity)

print()
if failures:
    print(f"{len(failures)} FAILURE(S): {failures}")
    sys.exit(1)
print("ALL TESTS PASS")
