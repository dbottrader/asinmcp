"""ASNB/3 sealed envelope: glyph state + hz checksum + seal chain.

    ⟦ASNB/3⟧ glyph=▲ hz=455 seq=1 prev=0000000000000000 seal=9ad3147c7d8accde
    <payload, any UTF-8, may be multiline>
    ⟦/ASNB⟧

    hz   = 432 + (sha256(payload_utf8)[0] % 144)
    seal = sha256(f"{glyph}{hz}{seq}{prev}{payload}".encode()).hexdigest()[:16]
           (concatenated with no separators; hz/seq as decimal text)

``seq`` increments per sender from 1; ``prev`` is the sender's previous seal
(genesis ``0000000000000000``). Envelopes are integrity-sealed, not encrypted.
Formula per SIGNING.md / SPEC.md in the ASIN-HHC agent-comms reference.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass

GLYPHS = {"task": "▲", "verdict": "●", "uncertainty": "◐", "receipt": "■"}
GLYPH_NAMES = {v: k for k, v in GLYPHS.items()}
GENESIS_PREV = "0" * 16

_ENV_RE = re.compile(
    r"⟦ASNB/3⟧ glyph=(\S) hz=(\d+) seq=(\d+) prev=([0-9a-f]{16}) "
    r"seal=([0-9a-f]{16})\n(.*)\n⟦/ASNB⟧",
    re.S,
)


def hz_of(payload: str) -> int:
    return 432 + (hashlib.sha256(payload.encode("utf-8")).digest()[0] % 144)


def seal_of(glyph: str, hz: int, seq: int, prev: str, payload: str) -> str:
    return hashlib.sha256(
        f"{glyph}{hz}{seq}{prev}{payload}".encode("utf-8")
    ).hexdigest()[:16]


@dataclass(frozen=True)
class Envelope:
    glyph: str
    hz: int
    seq: int
    prev: str
    seal: str
    payload: str

    @property
    def state(self) -> str:
        """'task' | 'verdict' | 'uncertainty' | 'receipt' | 'unknown'."""
        return GLYPH_NAMES.get(self.glyph, "unknown")

    def render(self) -> str:
        return (
            f"⟦ASNB/3⟧ glyph={self.glyph} hz={self.hz} seq={self.seq} "
            f"prev={self.prev} seal={self.seal}\n{self.payload}\n⟦/ASNB⟧"
        )

    __str__ = render

    def verify(self) -> tuple[bool, str]:
        """-> (ok, reason). Recomputes hz and seal; never trusts the header."""
        if self.glyph not in GLYPH_NAMES:
            return False, f"unknown glyph {self.glyph!r}"
        if hz_of(self.payload) != self.hz:
            return False, "hz mismatch (payload tampered or header forged)"
        if seal_of(self.glyph, self.hz, self.seq, self.prev, self.payload) != self.seal:
            return False, "seal mismatch (glyph/hz/seq/prev/payload altered)"
        return True, "VALID"

    @property
    def is_valid(self) -> bool:
        return self.verify()[0]


def parse_envelope(text: str) -> Envelope:
    m = _ENV_RE.search(text.strip())
    if not m:
        raise ValueError("not an ASNB/3 envelope")
    glyph, hz, seq, prev, seal, payload = m.groups()
    return Envelope(glyph, int(hz), int(seq), prev, seal, payload)


class Chain:
    """Per-sender seq/prev chain. Pass *path* to persist across restarts
    (JSON ``{"seq": n, "prev": seal}``) so a restart doesn't fork the chain.
    """

    def __init__(self, path: str | os.PathLike | None = None):
        self.path = path
        self.seq = 0
        self.prev = GENESIS_PREV
        if path and os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            self.seq, self.prev = int(data["seq"]), str(data["prev"])

    def seal(self, state: str, payload: str) -> Envelope:
        """Seal *payload* under state name ('task'/'verdict'/'uncertainty'/
        'receipt') or a literal glyph, advancing the chain."""
        glyph = GLYPHS.get(state, state)
        if glyph not in GLYPH_NAMES:
            raise ValueError(f"unknown state/glyph {state!r}; use one of {sorted(GLYPHS)}")
        self.seq += 1
        hz = hz_of(payload)
        env = Envelope(
            glyph, hz, self.seq, self.prev,
            seal_of(glyph, hz, self.seq, self.prev, payload), payload,
        )
        self.prev = env.seal
        if self.path:
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump({"seq": self.seq, "prev": self.prev}, fh)
        return env
