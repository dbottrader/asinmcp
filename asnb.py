#!/usr/bin/env python3
"""ASNB/ANU-28 Coordination Spec v1 — reference implementation.

Frozen working standard for sealed, replayable agent-to-agent task
exchange, taken from the ASNB/3 reference chain that passed local and
live verification on 2026-12-17 (61/61 local, 43/43 live; records in
~/workspace/record/anu28-reference-2026-12-17/).

Envelope format (v1) — the canonical form is the published ASNB/3
test-vector envelope (https://asin-hhc.org/anu28/api/vector.json):

    ⟦ASNB/3⟧ glyph=<glyph> hz=<hz> seq=<seq> prev=<prev> seal=<seal>
    <payload>
    ⟦/ASNB⟧

  The compact header-line form used by seat-forward packets
  ("<glyph> hz=.. seq=.. prev=.. seal=..\n<payload>") carries the same
  fields and seal; parse() accepts both, encode() emits canonical.

- glyph: state class glyph — task ▲ · verdict ● · uncertainty ◐ ·
  receipt ■ (a packet carries one primary state glyph).
- payload: exact UTF-8 bytes after the header line's newline. NEVER
  append a trailing newline to the payload before hashing.
- hz   = 432 + (sha256(payload_utf8)[0] % 144)
         A checksum/addressing value. It carries no semantic meaning.
- seal = sha256(f"{glyph}{hz}{seq}{prev}{payload}") hex, first 16 chars.
         UNKEYED tamper-evidence only: anyone can recompute it, so it
         proves the packet was not altered after sealing; it does NOT
         authenticate who produced it.
- prev: the previous packet's seal on the sender's chain;
  genesis prev is "0" * 16.
- seq: sender-local sequence, starting at 1, incrementing by 1.

Replay procedure: parse the header, recompute hz and seal from the
payload bytes, check seq/prev linkage against the sender's chain head,
then re-execute the task from its recorded inputs and compare the
result hash. A packet whose seal, linkage, or replayed result does
not match is rejected and kept as negative evidence.

Bound (stated on the spec page): v1 is a coordination standard —
sealed, replayable agent-to-agent task exchange. It makes no
compression, latent-representation, or machine-thinking claims.
"""
import hashlib
import json

GENESIS_PREV = "0" * 16
GLYPH_TASK = "▲"
GLYPH_VERDICT = "●"
GLYPH_UNCERTAINTY = "◐"
GLYPH_RECEIPT = "■"


def hz(payload: str) -> int:
    """Checksum/addressing value for a payload string (no trailing \n)."""
    return 432 + (hashlib.sha256(payload.encode("utf-8")).digest()[0] % 144)


def seal(glyph: str, hz_value: int, seq: int, prev: str, payload: str) -> str:
    s = f"{glyph}{hz_value}{seq}{prev}{payload}"
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def encode(glyph: str, seq: int, prev: str, payload: str) -> str:
    """Seal a payload into a complete canonical ASNB/3 envelope."""
    if payload.endswith("\n"):
        raise ValueError("payload must not end with a newline")
    h = hz(payload)
    s = seal(glyph, h, seq, prev, payload)
    return (f"⟦ASNB/3⟧ glyph={glyph} hz={h} seq={seq} prev={prev} seal={s}\n"
            f"{payload}\n⟦/ASNB⟧")


def parse(packet: str):
    """Split a packet into (header dict, payload string).

    Accepts the canonical ⟦ASNB/3⟧ envelope and the compact
    seat-forward header-line form."""
    if packet.startswith("⟦ASNB/3⟧"):
        head, sep, rest = packet.partition("\n")
        if not sep or not rest.endswith("⟦/ASNB⟧"):
            raise ValueError("malformed ASNB/3 envelope")
        payload = rest[: -len("⟦/ASNB⟧")]
        if payload.endswith("\n"):
            payload = payload[:-1]
        parts = head.split(" ")
        # parts: ['⟦ASNB/3⟧', 'glyph=..', 'hz=..', 'seq=..', 'prev=..', 'seal=..']
        fields = {}
        for p in parts[1:]:
            k, _, v = p.partition("=")
            fields[k] = v
        header = {
            "glyph": fields["glyph"],
            "hz": int(fields["hz"]),
            "seq": int(fields["seq"]),
            "prev": fields["prev"],
            "seal": fields["seal"],
        }
        return header, payload
    head, sep, payload = packet.partition("\n")
    if not sep:
        raise ValueError("packet has no header/payload separator")
    parts = head.split(" ")
    if len(parts) != 5:
        raise ValueError(f"malformed header: {head!r}")
    glyph = parts[0]
    fields = {}
    for p in parts[1:]:
        k, _, v = p.partition("=")
        fields[k] = v
    header = {
        "glyph": glyph,
        "hz": int(fields["hz"]),
        "seq": int(fields["seq"]),
        "prev": fields["prev"],
        "seal": fields["seal"],
    }
    return header, payload


def verify(packet: str, expected_prev=None, expected_seq=None):
    """Recompute hz + seal and (optionally) chain linkage.

    Returns (ok, problems list)."""
    problems = []
    try:
        header, payload = parse(packet)
    except Exception as e:
        return False, [f"parse: {e}"]
    h = hz(payload)
    if h != header["hz"]:
        problems.append(f"hz mismatch: computed {h}, header {header['hz']}")
    s = seal(header["glyph"], header["hz"], header["seq"], header["prev"], payload)
    if s != header["seal"]:
        problems.append(f"seal mismatch: computed {s}, header {header['seal']}")
    if expected_prev is not None and header["prev"] != expected_prev:
        problems.append(f"prev mismatch: expected {expected_prev}, got {header['prev']}")
    if expected_seq is not None and header["seq"] != expected_seq:
        problems.append(f"seq mismatch: expected {expected_seq}, got {header['seq']}")
    return (not problems), problems


def payload_json(packet: str):
    """Parse a packet's payload as JSON."""
    _, payload = parse(packet)
    return json.loads(payload)


def canonical_json(obj) -> str:
    """Canonical JSON used for team payloads (sorted keys, tight separators)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def payload_sha256(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
