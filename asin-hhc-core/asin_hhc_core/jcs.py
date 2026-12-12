"""RFC 8785 JSON Canonicalization Scheme (JCS).

True JCS, not json.dumps(sort_keys=True): keys sorted by UTF-16 code units,
strings escaped per RFC 8785 §3.2.2.2, numbers serialized per ECMAScript
Number::toString (RFC 8785 §3.2.2.3). Python <-> TypeScript byte parity.
"""
from __future__ import annotations

import math
from typing import Any

_ESCAPES = {
    '"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f",
    "\n": "\\n", "\r": "\\r", "\t": "\\t",
}


def _quote(s: str) -> str:
    out = ['"']
    for ch in s:
        if ch in _ESCAPES:
            out.append(_ESCAPES[ch])
        elif ord(ch) < 0x20:
            out.append("\\u%04x" % ord(ch))
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _number(x: float) -> str:
    """ECMAScript Number::toString for finite doubles."""
    if math.isnan(x) or math.isinf(x):
        raise ValueError("JCS: NaN/Infinity not allowed")
    if x == 0:
        return "0"  # covers -0.0
    # Shortest round-trip digits via repr, then reformat per ECMA rules.
    neg = x < 0
    ax = abs(x)
    r = repr(ax)
    if "e" in r or "E" in r:
        mant, exp = r.lower().split("e")
        exp = int(exp)
        digits = mant.replace(".", "").lstrip("0")
        # value = 0.digits * 10^(exp+1) style bookkeeping below
        point_pos = exp + 1  # digits before decimal point in plain form
    else:
        if "." in r:
            ip, fp = r.split(".")
        else:
            ip, fp = r, ""
        if ip != "0":
            digits = (ip + fp).lstrip("0")
            point_pos = len(ip)
        else:
            zeros = len(fp) - len(fp.lstrip("0"))
            digits = fp.lstrip("0")
            point_pos = -zeros
    digits = digits.rstrip("0") or "0"
    k = len(digits)
    n = point_pos  # value = digits * 10^(n-k)
    if k <= n <= 21:
        s = digits + "0" * (n - k)
    elif 0 < n <= 21:
        s = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        s = "0." + "0" * (-n) + digits
    else:
        e = n - 1
        if k == 1:
            s = digits + "e" + ("+" if e >= 0 else "-") + str(abs(e))
        else:
            s = digits[0] + "." + digits[1:] + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return ("-" if neg else "") + s


def canonical_json(data: Any) -> str:
    if data is None:
        return "null"
    if data is True:
        return "true"
    if data is False:
        return "false"
    if isinstance(data, int):
        if abs(data) > 2**53 - 1:
            # Beyond safe-integer: serialize as double per JCS number rules.
            return _number(float(data))
        return str(data)
    if isinstance(data, float):
        return _number(data)
    if isinstance(data, str):
        return _quote(data)
    if isinstance(data, (list, tuple)):
        return "[" + ",".join(canonical_json(v) for v in data) + "]"
    if isinstance(data, dict):
        # Sort by UTF-16 code units (RFC 8785 §3.2.3).
        keys = sorted(data.keys(), key=lambda k: str(k).encode("utf-16-be", "surrogatepass"))
        return "{" + ",".join(_quote(str(k)) + ":" + canonical_json(data[k]) for k in keys) + "}"
    raise TypeError(f"JCS: unsupported type {type(data).__name__}")
