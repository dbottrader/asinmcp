#!/usr/bin/env python3
"""Standalone ASNB/3 envelope linter for the ANU28-CPU/1 contribution bundle.

This verifies the published checksum/seal format. It does NOT authenticate a
sender, encrypt payloads, prove delivery, or establish that a CPU executed an
operation. The ASNB/3 seal is publicly recomputable tamper evidence only.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from dataclasses import dataclass
from pathlib import Path

GENESIS_PREV = "0" * 16
GLYPHS = {"▲": "task", "●": "verdict", "◐": "uncertainty", "■": "receipt"}
ENVELOPE_RE = re.compile(
    r"^⟦ASNB/3⟧ glyph=(\S+) hz=(\d+) seq=(\d+) "
    r"prev=([0-9a-f]{16}) seal=([0-9a-f]{16})\n"
    r"([\s\S]+)\n⟦/ASNB⟧$"
)

@dataclass(frozen=True)
class Envelope:
    glyph: str
    hz: int
    seq: int
    prev: str
    seal: str
    payload: str


def hz_of(payload: str) -> int:
    """ASNB/3 checksum bucket; hash UTF-8 payload bytes without a newline."""
    return 432 + (hashlib.sha256(payload.encode("utf-8")).digest()[0] % 144)


def seal_of(glyph: str, hz: int, seq: int, prev: str, payload: str) -> str:
    """ASNB/3 seal: concatenation, no separators, decimal hz/seq."""
    material = f"{glyph}{hz}{seq}{prev}{payload}".encode("utf-8")
    return hashlib.sha256(material).hexdigest()[:16]


def parse_envelope(text: str) -> Envelope:
    if "\r" in text:
        raise ValueError("E_PARSE: carriage returns are not canonical")
    match = ENVELOPE_RE.fullmatch(text)
    if not match:
        raise ValueError("E_PARSE: expected one complete ASNB/3 envelope")
    glyph, hz, seq, prev, seal, payload = match.groups()
    return Envelope(glyph, int(hz), int(seq), prev, seal, payload)


def verify(envelope: Envelope) -> None:
    if envelope.glyph not in GLYPHS:
        raise ValueError(f"E_GLYPH: unsupported ASNB/3 glyph {envelope.glyph!r}")
    if envelope.seq < 1:
        raise ValueError("E_SEQ: seq must be an integer >= 1")
    expected_hz = hz_of(envelope.payload)
    if envelope.hz != expected_hz:
        raise ValueError(
            f"E_HZ: header has {envelope.hz}; recomputed {expected_hz}"
        )
    expected_seal = seal_of(
        envelope.glyph, envelope.hz, envelope.seq, envelope.prev, envelope.payload
    )
    if envelope.seal != expected_seal:
        raise ValueError(
            f"E_SEAL: header has {envelope.seal}; recomputed {expected_seal}"
        )


def render(envelope: Envelope) -> str:
    return (
        f"⟦ASNB/3⟧ glyph={envelope.glyph} hz={envelope.hz} "
        f"seq={envelope.seq} prev={envelope.prev} seal={envelope.seal}\n"
        f"{envelope.payload}\n⟦/ASNB⟧"
    )


def selftest() -> None:
    # Exact shared vector from comms-sdk/js/vectors.json.
    payload = "vector-test: hello from the published test vector"
    expected = Envelope(
        glyph="▲", hz=455, seq=1, prev=GENESIS_PREV,
        seal="9ad3147c7d8accde", payload=payload,
    )
    verify(expected)
    assert hz_of(payload) == 455
    assert seal_of("▲", 455, 1, GENESIS_PREV, payload) == "9ad3147c7d8accde"
    assert parse_envelope(render(expected)) == expected

    # Negative controls: changing payload or a header field must fail.
    for altered in (
        Envelope("▲", 455, 1, GENESIS_PREV, expected.seal, payload + "!"),
        Envelope("▲", 456, 1, GENESIS_PREV, expected.seal, payload),
        Envelope("▲", 455, 2, GENESIS_PREV, expected.seal, payload),
    ):
        try:
            verify(altered)
        except ValueError:
            pass
        else:
            raise AssertionError("tamper control unexpectedly passed")

    print("PASS: shared ASNB/3 vector (hz=455, seal=9ad3147c7d8accde)")
    print("PASS: render/parse round-trip")
    print("PASS: payload, hz, and seq tamper controls rejected")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", help="UTF-8 text file containing one ASNB/3 envelope")
    parser.add_argument("--selftest", action="store_true", help="run the published shared vector and negative controls")
    args = parser.parse_args(argv)

    if args.selftest:
        selftest()
        return 0
    if not args.file:
        parser.error("provide a file or use --selftest")

    try:
        raw = Path(args.file).read_text(encoding="utf-8")
        envelope = parse_envelope(raw.strip("\n"))
        verify(envelope)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    print(
        f"PASS: glyph={envelope.glyph} state={GLYPHS[envelope.glyph]} "
        f"hz={envelope.hz} seq={envelope.seq} seal={envelope.seal}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
