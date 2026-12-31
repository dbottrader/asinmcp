#!/usr/bin/env python3
"""GLYPH-PIPE-1.1 reference implementation.

Implements the spec exactly: primitives -> normalization -> rings ->
traversal -> signal -> spectrum -> bitstream -> hash. Deterministic:
same canonical input always yields the same outputs.
"""
import json, math, hashlib, sys
import numpy as np

SPEC = "GLYPH-PIPE-1.1"
N = 4096  # pinned sample count

class GlyphPipeError(ValueError):
    """Raised for any input that violates the Section 1 contract."""

def validate(elements):
    # GLYPH-PIPE-1.1 Section 1, executable form (new in 1.1: v1.0 stated
    # this contract but the code did not enforce it).
    if not isinstance(elements, list) or len(elements) == 0:
        raise GlyphPipeError("GLYPH-PIPE-1.1 INVALID INPUT: formation must be a non-empty list")
    for i, e in enumerate(elements):
        if not isinstance(e, dict) or set(e.keys()) != {"cx", "cy", "r"}:
            raise GlyphPipeError(f"GLYPH-PIPE-1.1 INVALID INPUT: element {i} must be an object with exactly the keys cx, cy, r")
        for k in ("cx", "cy", "r"):
            v = e[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise GlyphPipeError(f"GLYPH-PIPE-1.1 INVALID INPUT: element {i} key {k} must be a finite number")
        if not e["r"] > 0:
            raise GlyphPipeError(f"GLYPH-PIPE-1.1 INVALID INPUT: element {i} radius must be > 0")
    return elements

def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)

def q4(x):  # quantize to 1e-4 grid, round-half-even (Python round is half-even)
    return round(float(x) * 10000) / 10000

def normalize(elements):
    # elements: [{"cx":..,"cy":..,"r":..}, ...] circles in any frame
    cx = sum(e["cx"] for e in elements) / len(elements)
    cy = sum(e["cy"] for e in elements) / len(elements)
    shifted = [{"cx": e["cx"] - cx, "cy": e["cy"] - cy, "r": e["r"]} for e in elements]
    scale = max(math.hypot(e["cx"], e["cy"]) + e["r"] for e in shifted)
    out = []
    for i, e in enumerate(shifted):
        out.append({"idx": i, "cx": q4(e["cx"] / scale), "cy": q4(e["cy"] / scale),
                    "r": q4(e["r"] / scale)})
    for e in out:
        e["d"] = q4(math.hypot(e["cx"], e["cy"]))
        e["theta"] = q4(math.degrees(math.atan2(e["cy"], e["cx"])) % 360.0)
    return out

RING_TOL = 0.05  # pinned banding tolerance (spec section 3)

def rings(elements):
    # Greedy anchor banding, largest distance first: a distance joins the
    # current band if it is within RING_TOL of the band's anchor (its
    # largest member), otherwise it anchors a new band.
    dists = sorted({e["d"] for e in elements}, reverse=True)
    bands = []  # list of (anchor_d, set_of_d)
    for d in dists:
        if bands and bands[-1][0] - d <= RING_TOL:
            bands[-1][1].add(d)
        else:
            bands.append((d, {d}))
    band = {}
    for i, (_, members) in enumerate(bands):
        for d in members:
            band[d] = i
    for e in elements:
        e["band"] = band[e["d"]]
    return elements

def traversal(elements):
    # outermost band first; within band: theta ascending, then r descending, then idx
    return sorted(elements, key=lambda e: (e["band"], e["theta"], -e["r"], e["idx"]))

def signal(seq):
    total_r = sum(e["r"] for e in seq)
    raw = [N * e["r"] / total_r for e in seq]
    dur = [int(math.floor(x)) for x in raw]
    rem = N - sum(dur)
    order = sorted(range(len(seq)), key=lambda i: (-(raw[i] - dur[i]), i))
    for i in order[:rem]:
        dur[i] += 1
    x = np.zeros(N)
    s = 0
    for e, d in zip(seq, dur):
        phi = math.radians(e["theta"])
        for j in range(d):
            x[s] = e["r"] * math.sin(2 * math.pi * s / N + phi)
            s += 1
    return x, dur

def spectrum(x):
    X = np.fft.rfft(x)
    M = np.abs(X)
    body = M[1:]
    T = body.mean() + 3 * body.std()
    peaks = []
    for k in range(1, len(M) - 1):
        if M[k] > T and M[k] > M[k - 1] and M[k] >= M[k + 1]:
            peaks.append((k, float(M[k])))
    peaks.sort(key=lambda p: (-p[1], p[0]))
    return [[k, round(m, 6)] for k, m in peaks[:16]], float(T)

def bitstream(seq):
    rs = sorted(e["r"] for e in seq)
    med = rs[(len(rs) - 1) // 2]  # lower median
    a = "".join("1" if e["r"] >= med else "0" for e in seq)
    b = ""
    for i in range(1, len(seq)):
        d = (seq[i]["theta"] - seq[i - 1]["theta"] + 180.0) % 360.0 - 180.0
        b += "1" if d < 0 else "0"  # clockwise = 1, CCW or zero = 0
    c = "".join("1" if e["band"] == 0 else "0" for e in seq)
    bits = a + b + c
    pad = (-len(bits)) % 8
    byts = int(bits + "0" * pad, 2).to_bytes((len(bits) + pad) // 8, "big") if bits else b""
    return {"rule_a_radius": a, "rule_b_turn": b, "rule_c_ring": c,
            "bits": bits, "bytes_hex": byts.hex(),
            "glyph_hash": hashlib.sha256(byts).hexdigest()}

def run(elements):
    validate(elements)
    els = rings(normalize(elements))
    seq = traversal(els)
    x, dur = signal(seq)
    peaks, thr = spectrum(x)
    rec = {"spec": SPEC,
           "runtime": {"python": sys.version.split()[0], "numpy": np.__version__},
           "input_hash": hashlib.sha256(canon(elements).encode()).hexdigest(),
           "traversal": [e["idx"] for e in seq],
           "durations": dur,
           "spectrum_threshold": round(thr, 6),
           "peaks": peaks,
           "encoding": bitstream(seq)}
    return rec

FIXTURE = [  # spec section 9 conformance fixture
    {"cx": 0.8, "cy": 0.0, "r": 0.9},                    # idx 0, theta 0
    {"cx": -0.4, "cy": 0.6928203230275509, "r": 0.5},    # idx 1, theta 120
    {"cx": -0.4, "cy": -0.6928203230275509, "r": 0.5},   # idx 2, theta 240
    {"cx": -0.15, "cy": 0.2598076211353316, "r": 0.2},   # idx 3, d 0.3, theta 120
]

CONTROL_SEED = 20261231  # pinned (spec section 7)
CONTROL_COUNT = 100      # pinned minimum

def control_formations(n_elements, count=CONTROL_COUNT, seed=CONTROL_SEED):
    rng = np.random.Generator(np.random.PCG64(seed))
    out = []
    for _ in range(count):
        els = []
        for _ in range(n_elements):
            ang = rng.uniform(0, 2 * math.pi)
            rad = 0.85 * math.sqrt(rng.uniform(0, 1))
            els.append({"cx": float(rad * math.cos(ang)), "cy": float(rad * math.sin(ang)),
                        "r": float(rng.uniform(0.1, 0.95))})
        out.append(els)
    return out

def peak_similarity(peaks_a, peaks_b):
    # GLYPH-PIPE-1.1 Section 8: SYMMETRIC one-to-one matching (repairs the
    # v1.0 matcher, which counted matches from A's side only and so gave
    # sim(A,B) != sim(B,A); counterexample in the 1.1 spec, Section 0).
    # Candidate pairs within +-1 bin, sorted by (|delta|, a, b); greedy
    # one-to-one assignment; Jaccard = m / (|A| + |B| - m).
    A = sorted({k for k, _ in peaks_a})
    B = sorted({k for k, _ in peaks_b})
    if not A and not B:
        return 1.0
    if not A or not B:
        return 0.0
    cands = sorted((abs(a - b), a, b) for a in A for b in B if abs(a - b) <= 1)
    used_a, used_b, m = set(), set(), 0
    for _, a, b in cands:
        if a not in used_a and b not in used_b:
            used_a.add(a); used_b.add(b); m += 1
    return m / (len(A) + len(B) - m)

def control_baseline(n_elements):
    recs = [run(f) for f in control_formations(n_elements)]
    sims = []
    for i in range(len(recs)):
        for j in range(i + 1, len(recs)):
            sims.append(peak_similarity(recs[i]["peaks"], recs[j]["peaks"]))
    sims.sort()
    def pct(p):
        return round(sims[min(len(sims) - 1, int(p * len(sims)))], 6)
    return {"controls": len(recs), "pairs": len(sims),
            "jaccard_mean": round(sum(sims) / len(sims), 6),
            "jaccard_p95": pct(0.95), "jaccard_p99": pct(0.99)}

if __name__ == "__main__":
    print(json.dumps(run(FIXTURE), indent=1))
    print(json.dumps({"control_baseline_for_fixture_size": control_baseline(len(FIXTURE))}, indent=1))
