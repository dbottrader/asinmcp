# Canon v1 — ASIN-HHC mesh ledger hash construction

The precise, pinned specification of how ASIN-HHC mesh ledger entry hashes
are computed, published so a stranger can reimplement it without reading
the mesh source. This is Witness 1 for the asinhhc C6 filing
(arc-open-governance/agent-consequence-challenge, issue #6): the Desk's
first-pass read recorded that canon-v1 row hashes could not be
independently recomputed because the construction was not public. It is
now. The reference implementation is `verify-canon-v1.py` beside this
file; the construction below is extracted verbatim from the mesh runtime
(`canon_v1` + the ledger append/verify path).

## 1. The entry

Each ledger entry carries these fields:

| field      | type   | meaning                                             |
|------------|--------|-----------------------------------------------------|
| `seq`      | int    | 1-based position in the chain                       |
| `ts`       | number | seconds since the Unix epoch (IEEE-754 double)      |
| `actor`    | string | who appended the entry                              |
| `kind`     | string | entry type                                          |
| `payload`  | string | the payload, as a JSON string (see §2)              |
| `prev_hash`| string | previous entry's `hash`; genesis uses 64 `0`s       |
| `hash`     | string | this entry's hash, 64 lowercase hex chars           |
| `canon`    | string | `"v1"` for canon-v1 entries; `"v0-compat"` for the legacy segment (§5) |

## 2. The payload string

At append time the payload object is serialized ONCE:

```
payload_string = json.dumps(payload_object, sort_keys=True)
```

That is Python's `json.dumps` with sorted keys, DEFAULT separators
(`", "` and `": "` — note the spaces) and the default `ensure_ascii=True`.
The resulting string is stored in the entry and is the exact string that
enters the hash. A verifier must use the stored string verbatim; parsing
and re-serializing the payload is a different byte string and will not
reproduce the hash.

## 3. The hash body and canon-v1 serialization

The hash is computed over a five-field object — exactly these keys, no
others (`seq` and `canon` do NOT enter the hash):

```
body = { "ts": ts, "actor": actor, "kind": kind,
         "payload": payload_string, "prev_hash": prev_hash }
```

Canon-v1 canonical bytes:

```
canon_v1(obj) = json.dumps(obj, sort_keys=True,
                           separators=(",", ":"),      # no whitespace
                           ensure_ascii=True            # non-ASCII escaped as \uXXXX
                          ).encode("utf-8")

hash = sha256(canon_v1(body)).hexdigest()               # lowercase hex
```

`ts` serializes as a JSON number in shortest round-trip decimal form
(Python `repr` of the double): e.g. `1792079440.0964274`. Integers-valued
doubles serialize without a fractional part only if the stored value is
an int; mesh timestamps are floats.

Known-answer byte examples for the canonicalization itself (any correct
implementation must reproduce these byte strings before hashing):

| object | canon-v1 bytes |
|--------|----------------|
| `{"b": 2, "a": 1}` | `{"a":1,"b":2}` |
| `{"z": [3, 2, 1], "a": {"y": "x"}}` | `{"a":{"y":"x"},"z":[3,2,1]}` |
| `{"k": "café"}` | `{"k":"caf\u00e9"}` |

## 4. Chain rules

Walk entries in `seq` order, tracking `prev`, initially the string of 64
`0` characters:

1. **Linkage (every entry):** `entry.prev_hash` must equal `prev`. After
   checking, set `prev = entry.hash`.
2. **Recompute (canon-v1 entries):** recompute §3 from the entry's stored
   fields; the result must equal `entry.hash`.
3. The chain head is the last entry's `hash`; the height is its `seq`.

A single altered field in any canon-v1 entry changes its recomputed hash
and fails rule 2 at that `seq`; an altered stored hash or `prev_hash`
fails rule 1 at the following entry at the latest.

## 5. The legacy segment (v0-compat, seq 1–15)

Entries 1–15 predate canon v1 and carry `canon = "v0-compat"`. The mesh
runtime's chain verification checks their linkage (rule 1) but does NOT
recompute their hashes under canon v1 — a disclosed limit, recorded as
such in the C6 filing and the Desk's read.

Their original construction is also public, so they can be recomputed
under their own rule — same five-field body (§3), serialized with
DEFAULT separators instead of the compact canon-v1 separators:

```
v0_hash = sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()
```

The companion verifier applies this as a separately-reported extension
verdict; it never merges it into the primary (mesh-semantics) verdict.
Under this rule, a payload alteration inside the legacy segment — which
linkage alone does not refuse — IS refused by recomputation.

## 6. Verifying the pinned snapshot

```
python3 verify-canon-v1.py ledger-export.json
```

Expected at the pin in `pin-manifest.json`: 800 entries, height 800,
785 canon-v1 hashes recomputed, 15 legacy entries, head
`b4f19bbe53cb27e021e256d3ffa34b6fc3eef998f91193ee95071db172527656`,
verdict PASS under both the primary and extension rules.

## 7. Scope honesty

A snapshot that recomputes clean proves the published chain is internally
consistent and unaltered since its hashes were computed. By itself it
cannot prove nothing was omitted before the snapshot was taken. Cross-
check the head against an independently witnessed head: the fleet's
third-party checkpoint at https://asin-hhc.org/checkpoint/status reports
the live mesh head from off-box (Cloudflare) storage.
