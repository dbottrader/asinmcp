# GLYPH-PIPE-1.1 — Geometry → Signal → Information Pipeline (correction release)

**Status:** normative spec, version 1.1, 2026-12-31. Reference
implementation: `glyph_pipe.py` and `test_glyph_pipe.py` (this directory).
GLYPH-PIPE-1.0 is preserved unmodified in `research/glyph-pipe/`; this
version supersedes it for validation and comparison. Stages 2–7 are
unchanged from 1.0 — every 1.0 output value carries over exactly.

## 0. What was wrong in 1.0 (the reason this version exists)

An external audit graded v1.0's implementation conformance WRONG on two
concrete defects, both confirmed by Ace against the checked-in code
before repair:

1. **Asymmetric similarity.** The v1.0 matcher counted matched peaks
   from the first argument's side only. Counterexample (v1.0 code,
   executed): for peak sets A = {2, 5, 7} and B = {2, 3, 5, 7, 9, 11,
   13, 15}, `similarity(A, B) = 0.375` but `similarity(B, A) = 0.5`.
   A similarity that depends on argument order is not a metric and
   cannot support clustering claims. Repaired in Section 8.
2. **Validation documented, not enforced.** v1.0 Section 1 stated the
   input contract (non-empty, r > 0, reject whole) but the code checked
   none of it. Repaired in Section 1; enforced by rejection tests.
3. **Unpinned runtime.** v1.0 records did not name the executing
   environment. Repaired in Section 9: the record now carries the
   runtime, and this spec pins the reference environment —
   **Python 3.12.3, NumPy 1.26.4**. Conformance grading: exact on
   traversal, durations, bits, and hashes; peak magnitudes are rounded
   to 6 decimals and are graded within the pinned environment.

v1.0's remaining grades, as audited: spec/pinned stages MATCH; ring-band
tolerance MATCH; fixture values independently recomputed MATCH (limited
scope); checked-in implementation independently executed NOT
ESTABLISHED; real spectral families NOT ESTABLISHED (no real-formation
dataset has been run; see Section 10).

## Governing rules

1. **Same input + same versioned rules = identical output.** Every
   choice that can change the output is pinned, versioned, and carried
   in the reproducibility record. No implicit parameters.
2. **Third-party reproducibility** of the bitstream and every
   intermediate stage, from the spec and input alone.
3. **Controls precede conclusions.** Failure to distinguish real
   formations from random controls is a valid negative result and is
   published as one.
4. **Layer separation.** Observed data, derived binary, interpretation:
   three layers. The binary is *derived by these rules*, never
   "contained in" a formation.
5. **Nothing invented.** Gallery records (ANU-28, Aionese, CP8,
   Glyph-State Runtime) are inputs and evidence with provenance —
   including unresolved provenance — kept explicit. Missing geometry or
   semantics are UNRESOLVED, never reconstructed by guesswork.

## 1. Input and validation (validation is executable in 1.1)

- A formation is a JSON list of circle primitives
  `[{"cx": n, "cy": n, "r": n}, ...]`; element index = list position.
- **Validation contract (enforced by `validate()`, raising
  `GlyphPipeError`):** the input must be a non-empty list; every element
  must be an object with *exactly* the keys `cx`, `cy`, `r`; every value
  must be a finite number (booleans are not numbers); every `r` must be
  > 0. Any violation rejects the whole formation — never partial
  processing, never silent repair. Rejection tests for each clause are
  in `test_glyph_pipe.py` (11 cases, all passing).
- Coordinates: Cartesian, y-up; angles counter-clockwise from +x, degrees
  [0, 360). Units arbitrary but consistent; Section 2 removes scale.
- Scope: circle primitives only. Arcs, segments, and image extraction
  remain UNRESOLVED (Section 10).

## 2. Extraction (normalization and features)

Translate by the centroid of centers; scale by the maximum extent
(|center| + r, post-translation) so it equals 1.0; quantize coordinates
and radii to a 1e-4 grid, round-half-even. Derived per element:
`d` = |center|, `theta` = atan2 in degrees mapped to [0, 360), both
quantized to 1e-4. Canonical serialization (sorted keys, separators
`(",", ":")`, ASCII) hashed with SHA-256 = **input hash**.

## 3. Rings

Greedy anchor banding over distinct `d`, largest first, tolerance
**0.05**: a distance joins the current band within 0.05 of the band's
anchor, else anchors a new band. Band 0 is outermost. (Exact-distance
banding fractured physical rings under frame shift; the tolerance is
the pinned fix.)

## 4. Traversal

Band ascending; within a band `theta` ascending; ties by larger `r`,
then lower index. The order is total.

## 5. Sampling

N = **4096**. Durations: floor of `N · r_i / Σr`, remainder distributed
one sample at a time to largest fractional parts, ties to earlier
traversal position; durations sum to exactly 4096. Signal:
`x[s] = r_i · sin(2π·s/N + φ_i)`, `φ_i = theta_i` in radians — radius →
amplitude, angular position → phase, radius share → duration, traversal
order → sequence.

## 6. Spectral analysis

Real FFT, length 4096, **no window** (rectangular, pinned). Magnitudes
`M[k]`, k = 0..2048; DC excluded. Threshold
`T = mean(M[1..2048]) + 3σ` (population std). Peaks: `M[k] > T`,
`M[k] > M[k−1]`, `M[k] ≥ M[k+1]`; sorted by magnitude desc, ties to
lower bin; top **16** recorded as `[bin, magnitude]` at 6 decimals.

## 7. Binary encoding

Traversal order, concatenated A+B+C. **A (radius):** `1` if
`r_i ≥ lower median(r)`. **B (turn):** wrapped step
`Δ = ((θ_i − θ_{i−1} + 180) mod 360) − 180`; `1` if Δ < 0 (clockwise)
else `0`. **C (ring):** `1` if band 0 else `0`. Packed MSB-first,
right zero-padded; **glyph hash** = SHA-256 of the packed bytes.

## 8. Controls and comparison (matcher repaired in 1.1)

- Controls: NumPy `Generator(PCG64(seed))`, **seed 20261231**; same
  element count as the study formation; centers uniform in the disk of
  radius 0.85 (angle uniform, radius 0.85·√U); radii uniform [0.1, 0.95];
  minimum **100** controls, run through Sections 2–7 unchanged.
- **Similarity (symmetric, one-to-one):** candidate peak pairs within
  **±1 bin**, sorted by (|Δbin|, a, b); greedy one-to-one assignment
  (each peak used at most once); with m matched pairs,
  `similarity = m / (|A| + |B| − m)`. Both empty → 1.0; exactly one
  empty → 0.0. Symmetric by construction; a 500-pair seeded property
  test asserts `sim(A,B) == sim(B,A)` (in `test_glyph_pipe.py`).
- **Acceptance:** ≥ **30** real formations; median real-vs-real
  similarity must exceed the **99th percentile** of control-vs-control
  similarity at the same element count. Otherwise the result is
  reported negative or inconclusive, numbers published either way.

## 9. Output (reproducibility record)

One JSON record per formation: `spec`, **`runtime` (`python`, `numpy`
versions of the executing environment — new in 1.1)**, `input_hash`,
`traversal`, `durations`, `spectrum_threshold`, `peaks`, `encoding`
(rules A/B/C, `bits`, `bytes_hex`, `glyph_hash`).

## 10. Conformance vector, control baseline, UNRESOLVED register

**Fixture** (input order matters): `(0.8, 0, r 0.9)`,
`(−0.4, 0.6928203230275509, r 0.5)`, `(−0.4, −0.6928203230275509, r 0.5)`,
`(−0.15, 0.2598076211353316, r 0.2)`. Expected under 1.1 — identical to
1.0, as required: input hash
`b677afe1641b8893e403d7129986f36cde6732d82d1f8b70ef94c0f223f7a872`;
traversal `[2, 0, 1, 3]`; durations `[976, 1755, 975, 390]`; threshold
`53.798777`; peaks `[[2, 702.211903], [5, 129.46013], [7, 128.856449],
[10, 76.175287], [14, 63.594017]]`; A `1110`, B `000`, C `1100`; bits
`11100001100`; bytes `e180`; glyph hash
`0fa991937a15063830649e34a07d6154f1ed0ab33f7ed5b37230dfc539a61f1d`.
Test suite: 15 tests, all passing (conformance, determinism, 11
rejections, matcher symmetry ×500, matcher sanity), Python 3.12.3 /
NumPy 1.26.4.

**Control baseline at fixture size (1.1 matcher):** 100 controls,
4 elements, 4,950 pairs: mean **0.527**, p95 **0.833**, p99 **1.000**.
Recorded plainly: under one-to-one matching, some random pairs reach
perfect similarity at this size, so the Section 8 criterion is
*unreachable by construction* at 4 elements (a median cannot exceed
1.0). Family studies under this spec require larger formations; the
number that proves it is published here rather than discovered later.

**UNRESOLVED in 1.1:** image → primitives extraction; arc/segment
primitives; provenance and semantics of the gallery formations; a real
formation dataset in input format (seat-extracted glyph engines and the
ANU-28 alphabet document exist in the local record; verified original
primitive geometry does not yet); whether any real set clears Section 8
— untested, no claim either way.

— GLYPH-PIPE-1.1, ASIN-HHC, 2026-12-31. v1.0 preserved; repairs are a
new version, never a silent edit — the same rule as the ledger.
