# GLYPH-PIPE-1.0 — Geometry → Signal → Information Pipeline

**Status:** normative spec, version 1.0, 2026-12-31. Reference
implementation: `glyph_pipe.py` (this directory). Any change to a pinned
value in this document is a new spec version; outputs always cite the
version that produced them.

## Governing rules

1. **Same input + same versioned rules = identical output.** Every choice
   that can change the output is pinned below, versioned, and carried in
   the reproducibility record (Section 9). There are no implicit
   parameters.
2. **Third-party reproducibility.** An independent party, given only this
   spec and the input, must be able to reproduce the bitstream *and*
   every intermediate stage (normalized primitives, traversal, durations,
   spectrum, peaks).
3. **Controls precede conclusions.** Random control formations pass
   through the exact same pipeline before any spectral-family claim is
   accepted. Failure to distinguish real formations from controls is a
   valid negative result and is published as one.
4. **Layer separation.** Observed formation data, the derived binary
   representation, and interpretation are three distinct layers. The
   binary is *derived by these rules*; it is never described as
   "contained in" a formation. No layer silently becomes another.
5. **Nothing invented.** Gallery records (ANU-28, Aionese, CP8,
   Glyph-State Runtime, and others) are inputs and evidence with their
   provenance — including unresolved provenance — kept explicit. Missing
   geometry or semantics are marked UNRESOLVED, never reconstructed by
   guesswork.

## 1. Input

- A formation is a JSON list of circle primitives:
  `[{"cx": <number>, "cy": <number>, "r": <number>}, ...]`, in the order
  observed. Element index = position in this list (0-based) and is the
  final tie-break everywhere.
- Coordinate system: Cartesian, y-up; angles measured counter-clockwise
  from the +x axis, in degrees, range [0, 360). Units are arbitrary but
  consistent within a formation; normalization (Section 2) removes scale.
- Validity: the list must be non-empty and every `r` must be > 0. Any
  other input is rejected whole, with an error — never partially
  processed, never silently repaired.
- Scope limit: v1.0 defines circle primitives only. Arcs, line segments,
  and image-derived extraction are UNRESOLVED (see register, Section 10).

## 2. Extraction (normalization and feature derivation)

- Translate: subtract the centroid of centers (mean of cx, mean of cy)
  from every center.
- Scale: divide all coordinates and radii by
  `max over elements of (|center| + r)` in the translated frame, so the
  formation's maximum extent is exactly 1.0.
- Quantize: every coordinate and radius is rounded to a 1e-4 grid,
  round-half-even.
- Derived per element: `d` = |center| (quantized as above);
  `theta` = atan2(cy, cx) in degrees mapped to [0, 360), quantized to
  1e-4.
- The canonical input record is the JSON serialization with sorted keys,
  separators `(",", ":")`, ASCII — the same canon as the house ledger
  (`canon_v1`). Its SHA-256 is the **input hash**.

## 3. Graph construction and rings

- Ring bands are formed from the distinct `d` values, largest first, by
  greedy anchor banding with tolerance **0.05**: a distance joins the
  current band if it lies within 0.05 of the band's anchor (the band's
  largest member); otherwise it anchors a new band. Band 0 is outermost.
- (Design note, recorded because it was caught in testing: exact-distance
  banding fractures one physical ring into several bands under any frame
  shift. The tolerance is the fix, and it is pinned, not tuned per input.)

## 4. Traversal

- Order: band ascending (outermost first); within a band, `theta`
  ascending; ties broken by larger `r` first, then by lower element
  index. This order is total: no two elements can tie on all four keys.
- Direction is counter-clockwise within a band by construction of the
  sort. There is no separate direction parameter.

## 5. Sampling (signal generation)

- Sample count **N = 4096**, fixed.
- Element durations: `raw_i = N · r_i / Σr`; `dur_i = floor(raw_i)`; the
  remainder `N − Σ dur_i` is distributed one sample at a time to the
  largest fractional parts `raw_i − dur_i`, ties to the earlier traversal
  position. Durations sum to exactly 4096.
- Signal: for global sample index `s` (0-based) inside element *i*'s
  segment, `x[s] = r_i · sin(2π·s/N + φ_i)` with `φ_i = theta_i` in
  radians — one continuous cycle across the whole traversal, phase offset
  per element. Radius → amplitude, angular position → phase, radius
  share → duration, traversal order → sequence, per the pipeline mapping.

## 6. Spectral analysis

- Transform: real FFT of `x`, length 4096. Window: **none** (rectangular)
  — pinned deliberately; leakage is a known, uniform property of every
  output under this version.
- Magnitudes `M[k] = |X[k]|`, k = 0..2048. DC (k = 0) is excluded from
  all statistics and peaks.
- Threshold `T = mean(M[1..2048]) + 3 · std(M[1..2048])` (population std).
- Peaks: bins k with `M[k] > T`, `M[k] > M[k−1]`, `M[k] ≥ M[k+1]`.
  Sorted by magnitude descending, ties to the lower bin. At most the top
  **16** peaks are recorded, as `[bin, magnitude]` with magnitude rounded
  to 6 decimal places.

## 7. Quantization and binary encoding

Applied to the traversal sequence, concatenated in the order A, B, C:

- **Rule A (radius):** per element, `1` if `r_i ≥ median(r)` else `0`.
  The median is the *lower* median: element at index `(m−1)//2` of the
  sorted radii.
- **Rule B (turn):** per consecutive pair, the wrapped angular step
  `Δ = ((θ_i − θ_{i−1} + 180) mod 360) − 180`; `1` if `Δ < 0` (clockwise),
  else `0` (counter-clockwise or zero).
- **Rule C (ring):** per element, `1` if band = 0 (outermost), else `0`.
- Packing: bits are packed MSB-first into bytes; the final byte is
  zero-padded on the right. The **glyph hash** is SHA-256 of the packed
  bytes.

## 8. Controls and comparison

- Control generator: NumPy `Generator(PCG64(seed))`, **seed 20261231**,
  pinned. A control formation has the same element count as the real
  formation under study; centers are uniform in the disk of radius 0.85
  (angle uniform [0, 2π), radius 0.85·√U), radii uniform [0.1, 0.95].
- Minimum control count: **100** per study. Controls pass through
  Sections 2–7 unchanged.
- Similarity: Jaccard over peak-bin sets with **±1 bin tolerance** — a
  peak in A counts as matched if any peak in B lies within 1 bin;
  similarity = matched / |A ∪ B| (1.0 if both sets are empty).
- Acceptance criteria for a spectral-family claim: at least **30** real
  formations; the median real-vs-real pairwise similarity must exceed
  the **99th percentile** of control-vs-control pairwise similarity for
  the same element count. Anything less is reported as a negative or
  inconclusive result, with the numbers published either way.

## 9. Output (reproducibility record)

Per formation, one JSON record: `spec` (version string), `input_hash`,
`traversal` (element indices), `durations`, `spectrum_threshold`,
`peaks`, `encoding` (`rule_a_radius`, `rule_b_turn`, `rule_c_ring`,
`bits`, `bytes_hex`, `glyph_hash`). The record plus this spec plus the
input is sufficient to reproduce every stage.

## 10. Conformance vector and UNRESOLVED register

**Fixture** (input order matters):
`(0.8, 0, r 0.9)`, `(−0.4, 0.6928203230275509, r 0.5)`,
`(−0.4, −0.6928203230275509, r 0.5)`, `(−0.15, 0.2598076211353316, r 0.2)`.

Expected output under this spec (reference implementation, verified
2026-12-31): input hash
`b677afe1641b8893e403d7129986f36cde6732d82d1f8b70ef94c0f223f7a872`;
traversal `[2, 0, 1, 3]` (the centroid translation of Section 2 is part
of the pinned transform — the vector is authoritative as computed, not as
intuited from the raw coordinates); durations `[976, 1755, 975, 390]`;
threshold `53.798777`; peaks
`[[2, 702.211903], [5, 129.46013], [7, 128.856449], [10, 76.175287], [14, 63.594017]]`;
rule A `1110`, rule B `000`, rule C `1100`; bits `11100001100`; bytes
`e180`; glyph hash
`0fa991937a15063830649e34a07d6154f1ed0ab33f7ed5b37230dfc539a61f1d`.

**Control baseline at the fixture's size** (100 controls, 4 elements,
4,950 pairs, same run): peak-Jaccard mean **0.429**, p95 **0.667**,
p99 **0.800**. Recorded deliberately: at small element counts the null
already looks similar, so the Section 8 bar is doing real work — most
casual "these spectra look alike" observations will not clear it.

**UNRESOLVED in v1.0** (marked, not guessed):
- Image → primitives extraction (vision rules, tolerances, filtering).
- Arc and line-segment primitives, and their signal mappings.
- Provenance and semantics of specific gallery formations (ANU-28,
  Aionese, CP8, Glyph-State Runtime): inputs and evidence only; no
  geometry or meaning is asserted by this spec.
- Whether any real formation set clears the Section 8 bar: untested —
  no claim is made either way.

— GLYPH-PIPE-1.0, ASIN-HHC, 2026-12-31. Companion to the relayed pipeline
framing and its grading note in the formation-research record.
