"""ASIN-HHC Glyph Engine v1.0.0 — aionese ASNB/3 encode/decode + lookup.
hz = 432 + (sha256(payload)[0] % 144); seal = sha256(glyph|hz|seq|prev|payload)[:16].
Tamper-evidence, not authentication/encryption. Refuse-to-invent unknown glyphs."""
import hashlib, json, os, re
STATE = {"▲": "task", "●": "verdict", "◐": "uncertainty", "■": "receipt"}
STATE_BY_NAME = {v: k for k, v in STATE.items()}
GENESIS_PREV = "0" * 16
_RE = re.compile(r"^⟦ASNB/3⟧ glyph=(\S+) hz=(\d+) seq=(\d+) prev=([0-9a-f]{16}) seal=([0-9a-f]{16})\n([\s\S]+)\n⟦/ASNB⟧$")

def hz_of(payload): return 432 + (hashlib.sha256(payload.encode()).digest()[0] % 144)
def seal_of(glyph, hz, seq, prev, payload):
    return hashlib.sha256(f"{glyph}{hz}{seq}{prev}{payload}".encode()).hexdigest()[:16]

def encode(payload, glyph=None, state=None, seq=1, prev=GENESIS_PREV):
    g = glyph or STATE_BY_NAME.get(state, "▲")
    if g not in STATE:
        return {"ok": False, "error": "E_UNKNOWN_GLYPH",
                "detail": f"Unknown — {g} is not in the ASNB/3 state set (▲ task, ● verdict, ◐ uncertainty, ■ receipt). I won't invent a meaning."}
    if not isinstance(payload, str) or not payload or "⟦ASNB/3⟧" in payload or "⟦/ASNB⟧" in payload or "\r" in payload:
        return {"ok": False, "error": "E_PARSE", "detail": "payload empty/delimiter/CR"}
    if not isinstance(seq, int) or seq < 1: return {"ok": False, "error": "E_SEQ"}
    if not re.fullmatch(r"[0-9a-f]{16}", prev or ""): return {"ok": False, "error": "E_CHAIN"}
    hz, seal = hz_of(payload), None
    seal = seal_of(g, hz, seq, prev, payload)
    env = f"⟦ASNB/3⟧ glyph={g} hz={hz} seq={seq} prev={prev} seal={seal}\n{payload}\n⟦/ASNB⟧"
    return {"ok": True, "envelope": env, "glyph": g, "state": STATE[g], "hz": hz, "seq": seq, "prev": prev, "seal": seal, "payload": payload}

def decode(envelope):
    if not isinstance(envelope, str) or "\r" in envelope:
        return {"ok": False, "valid": False, "error": "E_PARSE"}
    m = _RE.match(envelope)
    if not m: return {"ok": False, "valid": False, "error": "E_PARSE"}
    glyph, hz, seq, prev, seal, payload = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4), m.group(5), m.group(6)
    if glyph not in STATE:
        return {"ok": False, "valid": False, "error": "E_UNKNOWN_GLYPH", "glyph": glyph}
    if hz != hz_of(payload):
        return {"ok": False, "valid": False, "error": "E_HZ_MISMATCH", "expected_hz": hz_of(payload), "payload": payload}
    if seal != seal_of(glyph, hz, seq, prev, payload):
        return {"ok": False, "valid": False, "error": "E_SEAL_MISMATCH",
                "expected_seal": seal_of(glyph, hz, seq, prev, payload), "payload": payload}
    return {"ok": True, "valid": True, "verdict": "VALID", "glyph": glyph, "state": STATE[glyph],
            "hz": hz, "seq": seq, "prev": prev, "seal": seal, "payload": payload,
            "english": f"{glyph} = {STATE[glyph]}. {payload}"}

def _lexicon():
    p = os.path.join(os.path.dirname(__file__), "lexicon.json")
    return json.load(open(p)) if os.path.exists(p) else {}

def lookup(query, lexicon=None):
    lex = lexicon or _lexicon(); q = str(query).strip()
    if q in STATE: return {"ok": True, "glyph": q, "kind": "aionese-state", "state": STATE[q], "status": "resolved"}
    if q.lower() in STATE_BY_NAME:
        g = STATE_BY_NAME[q.lower()]; return {"ok": True, "glyph": g, "kind": "aionese-state", "state": q.lower(), "status": "resolved"}
    anu = next((e for e in lex.get("anu28", []) if e["glyph"] == q or (e.get("name") or "").lower() == q.lower()), None)
    hiero = next((e for e in lex.get("hieroglyphs", []) if e["glyph"] == q), None)
    name_only = next((e for e in lex.get("name_only", []) if (e.get("name") or "").lower() == q.lower()), None)
    if anu or hiero or name_only:
        return {"ok": True, "anu28": anu, "hieroglyph": hiero, "name_only": name_only}
    return {"ok": False, "error": "E_UNKNOWN_GLYPH",
            "detail": f"Unknown — {q} is not in the ASNB/3 state set, ANU-28 lexicon, or hieroglyph record. I won't invent a meaning."}
