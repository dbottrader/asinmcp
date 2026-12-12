"""ASIN-HHC E2EE v1: Ed25519 identity -> X25519 ECDH + ChaCha20-Poly1305.

Stdlib only. This module replaces the unauthenticated HMAC-keystream XOR
design reviewed 2026-12-12 (see E2EE-AUDIT-2026-12-12.md): encryption is
AEAD (ChaCha20-Poly1305, RFC 8439), the header is bound as AAD, and no
plaintext hash is published.

Modes
-----
``ephemeral`` (default, preferred)
    Fresh X25519 ephemeral per message, ECDH against the recipient's
    converted static X25519 public key. Sender-compromise does not decrypt
    past messages. Recipient static-key compromise still does (no ratchet /
    prekeys yet — stated bound, not hidden).
``static`` (compatibility with the original proposal)
    Converted-static to converted-static ECDH. Same shared secret every
    message; uniqueness comes only from the random AEAD nonce + HKDF salt.
    No forward secrecy either direction. Prefer ``ephemeral``.

Identity note: the hub identity in this SDK is secp256k1/BIP-340
(``identity.py``), NOT Ed25519. E2EE keys are a separate Ed25519 keypair;
bind them to a hub agent by publishing the Ed25519 pubkey signed by the
hub identity (directory/TOFU fingerprint) or a relay can MITM by swapping
keys. The 428 harmonic constant is a domain-separation label in HKDF info;
it adds no entropy and no security.

Pure-Python crypto is not constant-time. Fine at agent message rates in a
process you control; use a vetted library (``cryptography``/libsodium) for
high-value keys in hostile multi-tenant processes.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from dataclasses import dataclass

DOMAIN = "ASIN-HHC-E2EE-v1"
_P = 2**255 - 19
_A24 = 121665  # (486662 - 2) / 4 for Curve25519 Montgomery ladder


class E2EEError(ValueError):
    """Any E2EE failure. Callers should map this to HTTP 422, undifferentiated."""


def _b64e(b: bytes) -> str:
    return base64.b64encode(b).decode("ascii")


def _b64d(s: str) -> bytes:
    try:
        return base64.b64decode(s, validate=True)
    except Exception as exc:
        raise E2EEError("invalid base64") from exc


def _hex32(value: str, what: str) -> bytes:
    try:
        raw = bytes.fromhex(value)
    except Exception as exc:
        raise E2EEError(f"{what} must be hex") from exc
    if len(raw) != 32:
        raise E2EEError(f"{what} must be 32 bytes (64 hex chars)")
    return raw


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


# ------------------------------------------------------------------ X25519
def x25519(scalar: bytes, u_bytes: bytes) -> bytes:
    """RFC 7748 X25519. Rejects all-zero output (small-order peer key)."""
    if len(scalar) != 32 or len(u_bytes) != 32:
        raise E2EEError("x25519 inputs must be 32 bytes")
    k = bytearray(scalar)
    k[0] &= 248
    k[31] &= 127
    k[31] |= 64
    n = int.from_bytes(k, "little")
    x1 = int.from_bytes(u_bytes, "little") & ((1 << 255) - 1)
    x2, z2, x3, z3, swap = 1, 0, x1, 1, 0
    for t in range(254, -1, -1):
        bit = (n >> t) & 1
        swap ^= bit
        if swap:
            x2, x3 = x3, x2
            z2, z3 = z3, z2
        swap = bit
        a = (x2 + z2) % _P
        aa = a * a % _P
        b = (x2 - z2) % _P
        bb = b * b % _P
        e = (aa - bb) % _P
        c = (x3 + z3) % _P
        d = (x3 - z3) % _P
        da = d * a % _P
        cb = c * b % _P
        x3 = (da + cb) ** 2 % _P
        z3 = x1 * (da - cb) ** 2 % _P
        x2 = aa * bb % _P
        z2 = e * (aa + _A24 * e) % _P
    if swap:
        x2, x3 = x3, x2
        z2, z3 = z3, z2
    result = x2 * pow(z2, _P - 2, _P) % _P
    out = result.to_bytes(32, "little")
    if out == b"\x00" * 32:
        raise E2EEError("x25519 all-zero shared secret (small-order peer key)")
    return out


def x25519_public(scalar: bytes) -> bytes:
    return x25519(scalar, (9).to_bytes(32, "little"))


# ------------------------------------------------------- Ed25519 <-> X25519
def ed25519_priv_to_x25519(ed_seed: bytes) -> bytes:
    """RFC 8032 seed -> clamped X25519 scalar (libsodium conversion)."""
    if len(ed_seed) != 32:
        raise E2EEError("ed25519 seed must be 32 bytes")
    h = bytearray(hashlib.sha512(ed_seed).digest()[:32])
    h[0] &= 248
    h[31] &= 127
    h[31] |= 64
    return bytes(h)


def ed25519_pub_to_x25519(ed_pub: bytes) -> bytes:
    """Birational map Edwards y -> Montgomery u = (1+y)/(1-y) mod p."""
    if len(ed_pub) != 32:
        raise E2EEError("ed25519 pubkey must be 32 bytes")
    yb = bytearray(ed_pub)
    yb[31] &= 0x7F
    y = int.from_bytes(yb, "little")
    if y >= _P:
        raise E2EEError("ed25519 pubkey y out of range (non-canonical)")
    if y == 1:
        raise E2EEError("ed25519 pubkey y=1 has no Montgomery image")
    u = (1 + y) * pow((1 - y) % _P, _P - 2, _P) % _P
    if u == 0:
        raise E2EEError("converted x25519 pubkey is small-order")
    return u.to_bytes(32, "little")


# ------------------------------------------------------------------ Ed25519
# Extended twisted-Edwards coordinates; RFC 8032 sign/verify.
_D = (-121665 * pow(121666, _P - 2, _P)) % _P
_I = pow(2, (_P - 1) // 4, _P)
_L = 2**252 + 27742317777372353535851937790883648493


def _ed_xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = x * _I % _P
    if (x * x - xx) % _P != 0:
        raise E2EEError("point not on Ed25519 curve")
    if x % 2 != 0:
        x = _P - x
    return x


_BY = 4 * pow(5, _P - 2, _P) % _P
_BX = _ed_xrecover(_BY)
_B = (_BX, _BY, 1, _BX * _BY % _P)  # extended (X, Y, Z, T)
_IDENT = (0, 1, 1, 0)


def _ed_add(Pt, Qt):
    x1, y1, z1, t1 = Pt
    x2, y2, z2, t2 = Qt
    a = (y1 - x1) * (y2 - x2) % _P
    b = (y1 + x1) * (y2 + x2) % _P
    c = 2 * _D * t1 * t2 % _P
    d = 2 * z1 * z2 % _P
    e, f, g, h = (b - a) % _P, (d - c) % _P, (d + c) % _P, (b + a) % _P
    return (e * f % _P, g * h % _P, f * g % _P, e * h % _P)


def _ed_mul(s: int, Pt=_B):
    r = _IDENT
    while s:
        if s & 1:
            r = _ed_add(r, Pt)
        Pt = _ed_add(Pt, Pt)
        s >>= 1
    return r


def _ed_encode(Pt) -> bytes:
    x, y, z, _t = Pt
    zi = pow(z, _P - 2, _P)
    ax, ay = x * zi % _P, y * zi % _P
    bits = ay | ((ax & 1) << 255)
    return bits.to_bytes(32, "little")


def _ed_decode(raw: bytes):
    if len(raw) != 32:
        raise E2EEError("ed25519 point must be 32 bytes")
    bits = int.from_bytes(raw, "little")
    y, sign = bits & ((1 << 255) - 1), bits >> 255
    if y >= _P:
        raise E2EEError("ed25519 point y out of range")
    x = _ed_xrecover(y)
    if (x & 1) != sign:
        x = _P - x
    return (x, y, 1, x * y % _P)


def ed25519_public(seed: bytes) -> bytes:
    if len(seed) != 32:
        raise E2EEError("ed25519 seed must be 32 bytes")
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(ed25519_priv_to_x25519(seed), "little")
    return _ed_encode(_ed_mul(a))


def ed25519_sign(seed: bytes, msg: bytes) -> bytes:
    if len(seed) != 32:
        raise E2EEError("ed25519 seed must be 32 bytes")
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(ed25519_priv_to_x25519(seed), "little")
    pub = _ed_encode(_ed_mul(a))
    r = int.from_bytes(hashlib.sha512(h[32:] + msg).digest(), "little") % _L
    r_enc = _ed_encode(_ed_mul(r))
    k = int.from_bytes(hashlib.sha512(r_enc + pub + msg).digest(), "little") % _L
    s = (r + k * a) % _L
    return r_enc + s.to_bytes(32, "little")


def ed25519_verify(pub: bytes, msg: bytes, sig: bytes) -> bool:
    try:
        if len(pub) != 32 or len(sig) != 64:
            return False
        s = int.from_bytes(sig[32:], "little")
        if s >= _L:
            return False
        r_pt = _ed_decode(sig[:32])
        a_pt = _ed_decode(pub)
        k = int.from_bytes(hashlib.sha512(sig[:32] + pub + msg).digest(), "little") % _L
        # [S]B == R + [k]A  (cofactorless, RFC 8032 reference check)
        return _ed_encode(_ed_mul(s)) == _ed_encode(_ed_add(r_pt, _ed_mul(k, a_pt)))
    except Exception:
        return False


# ------------------------------------------------------------------ HKDF
def hkdf_sha256(ikm: bytes, salt: bytes, info: bytes, length: int = 32) -> bytes:
    if not salt:
        salt = b"\x00" * 32
    prk = hmac.new(salt, ikm, hashlib.sha256).digest()
    out, t, counter = b"", b"", 1
    while len(out) < length:
        t = hmac.new(prk, t + info + bytes([counter]), hashlib.sha256).digest()
        out += t
        counter += 1
    return out[:length]


# ------------------------------------------------------- ChaCha20-Poly1305
def _rotl32(v: int, n: int) -> int:
    return ((v << n) | (v >> (32 - n))) & 0xFFFFFFFF


def _qr(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF; s[d] = _rotl32(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF; s[b] = _rotl32(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF; s[d] = _rotl32(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF; s[b] = _rotl32(s[b] ^ s[c], 7)


def _chacha20_block(key: bytes, counter: int, nonce: bytes) -> bytes:
    consts = b"expand 32-byte k"
    state = [
        int.from_bytes(consts[i:i + 4], "little") for i in range(0, 16, 4)
    ] + [
        int.from_bytes(key[i:i + 4], "little") for i in range(0, 32, 4)
    ] + [counter] + [
        int.from_bytes(nonce[i:i + 4], "little") for i in range(0, 12, 4)
    ]
    work = state[:]
    for _ in range(10):
        _qr(work, 0, 4, 8, 12); _qr(work, 1, 5, 9, 13)
        _qr(work, 2, 6, 10, 14); _qr(work, 3, 7, 11, 15)
        _qr(work, 0, 5, 10, 15); _qr(work, 1, 6, 11, 12)
        _qr(work, 2, 7, 8, 13); _qr(work, 3, 4, 9, 14)
    return b"".join(
        ((work[i] + state[i]) & 0xFFFFFFFF).to_bytes(4, "little") for i in range(16)
    )


def _chacha20_xor(key: bytes, nonce: bytes, data: bytes, counter: int = 1) -> bytes:
    out = bytearray()
    for off in range(0, len(data), 64):
        block = _chacha20_block(key, counter, nonce)
        chunk = data[off:off + 64]
        out.extend(a ^ b for a, b in zip(chunk, block))
        counter += 1
    return bytes(out)


def _poly1305_mac(msg: bytes, key: bytes) -> bytes:
    r = int.from_bytes(key[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    s = int.from_bytes(key[16:], "little")
    acc, prime = 0, (1 << 130) - 5
    for off in range(0, len(msg), 16):
        chunk = msg[off:off + 16]
        n = int.from_bytes(chunk, "little") + (1 << (8 * len(chunk)))
        acc = (acc + n) * r % prime
    return ((acc + s) % (1 << 128)).to_bytes(16, "little")


def _pad16(b: bytes) -> bytes:
    return b"" if len(b) % 16 == 0 else b"\x00" * (16 - len(b) % 16)


def chacha20poly1305_encrypt(key: bytes, nonce: bytes, plaintext: bytes, aad: bytes = b"") -> bytes:
    """Returns ciphertext || 16-byte tag."""
    if len(key) != 32 or len(nonce) != 12:
        raise E2EEError("chacha20-poly1305 key=32B nonce=12B")
    otk = _chacha20_block(key, 0, nonce)[:32]
    ct = _chacha20_xor(key, nonce, plaintext, counter=1)
    mac_data = (
        aad + _pad16(aad) + ct + _pad16(ct)
        + len(aad).to_bytes(8, "little") + len(ct).to_bytes(8, "little")
    )
    return ct + _poly1305_mac(mac_data, otk)


def chacha20poly1305_decrypt(key: bytes, nonce: bytes, ct_and_tag: bytes, aad: bytes = b"") -> bytes:
    if len(key) != 32 or len(nonce) != 12 or len(ct_and_tag) < 16:
        raise E2EEError("chacha20-poly1305 bad input")
    ct, tag = ct_and_tag[:-16], ct_and_tag[-16:]
    otk = _chacha20_block(key, 0, nonce)[:32]
    mac_data = (
        aad + _pad16(aad) + ct + _pad16(ct)
        + len(aad).to_bytes(8, "little") + len(ct).to_bytes(8, "little")
    )
    if not hmac.compare_digest(_poly1305_mac(mac_data, otk), tag):
        raise E2EEError("AEAD authentication failed (422)")
    return _chacha20_xor(key, nonce, ct, counter=1)


# ------------------------------------------------------------------ envelope
@dataclass(frozen=True)
class E2EEIdentity:
    """Ed25519 seed + derived pubkeys. Secret never repr'd."""

    seed_hex: str

    @classmethod
    def generate(cls) -> "E2EEIdentity":
        return cls(secrets.token_hex(32))

    @property
    def seed(self) -> bytes:
        return _hex32(self.seed_hex, "ed25519 seed")

    @property
    def pubkey_hex(self) -> str:
        return ed25519_public(self.seed).hex()

    @property
    def x25519_pubkey_hex(self) -> str:
        return ed25519_pub_to_x25519(ed25519_public(self.seed)).hex()

    @property
    def fingerprint(self) -> str:
        """TOFU fingerprint to pin/compare out-of-band."""
        return hashlib.sha256(bytes.fromhex(self.pubkey_hex)).hexdigest()[:32]

    def __repr__(self) -> str:
        return f"E2EEIdentity(pubkey={self.pubkey_hex!r}, fingerprint={self.fingerprint!r})"


def _session_key(shared: bytes, sender_id: str, recipient_id: str,
                 mode: str, harmonic: int, salt: bytes) -> bytes:
    info = f"{DOMAIN}|{mode}|{sender_id}|{recipient_id}|{harmonic}".encode()
    return hkdf_sha256(shared, salt, info, 32)


def encrypt(
    plaintext: bytes,
    *,
    sender: E2EEIdentity,
    sender_id: str,
    recipient_id: str,
    recipient_pubkey_hex: str,
    mode: str = "ephemeral",
    harmonic_constant: int = 428,
    seq: int = 1,
    _ephemeral_priv: bytes | None = None,
    _nonce: bytes | None = None,
    _timestamp: int | None = None,
) -> dict:
    """Encrypt + sign. Returns a JSON-serializable envelope dict.

    ``_ephemeral_priv``/``_nonce``/``_timestamp`` exist only for test vectors.
    """
    if mode not in ("ephemeral", "static"):
        raise E2EEError("mode must be 'ephemeral' or 'static'")
    recipient_x_pub = ed25519_pub_to_x25519(_hex32(recipient_pubkey_hex, "recipient pubkey"))
    if mode == "ephemeral":
        eph_priv = _ephemeral_priv or os.urandom(32)
        eph_pub = x25519_public(eph_priv)
        shared = x25519(eph_priv, recipient_x_pub)
        salt = eph_pub + recipient_x_pub
    else:
        eph_pub = b""
        shared = x25519(ed25519_priv_to_x25519(sender.seed), recipient_x_pub)
        salt = ed25519_pub_to_x25519(ed25519_public(sender.seed)) + recipient_x_pub
    nonce = _nonce or os.urandom(12)
    if len(nonce) != 12:
        raise E2EEError("nonce must be 12 bytes")
    header = {
        "v": 1,
        "alg": "X25519-ECDH+HKDF-SHA256+ChaCha20-Poly1305+Ed25519",
        "mode": mode,
        "from": sender_id,
        "to": recipient_id,
        "sender_pubkey": sender.pubkey_hex,
        "recipient_pubkey": recipient_pubkey_hex.lower(),
        "ephemeral_pubkey": eph_pub.hex() if eph_pub else None,
        "nonce": nonce.hex(),
        "harmonic_constant": harmonic_constant,
        "seq": seq,
        "timestamp": _timestamp if _timestamp is not None else int(time.time()),
    }
    aad = canonical_json(header).encode()
    key = _session_key(shared, sender_id, recipient_id, mode, harmonic_constant, salt)
    ct = chacha20poly1305_encrypt(key, nonce, plaintext, aad)
    signing_material = aad + b"." + _b64e(ct).encode()
    return {
        "header": header,
        "ciphertext": _b64e(ct),
        "signature": ed25519_sign(sender.seed, signing_material).hex(),
    }


def decrypt(
    envelope: dict,
    *,
    recipient: E2EEIdentity,
    expected_sender_pubkey_hex: str | None = None,
    max_age_seconds: int | None = 300,
    _now: int | None = None,
) -> bytes:
    """Verify signature + AEAD, return plaintext. Raises E2EEError (422).

    Pin ``expected_sender_pubkey_hex`` (directory/TOFU); without it, any
    keypair can claim any ``from`` id — signature proves key possession,
    not identity binding. Replay protection beyond the timestamp window
    (seq tracking) is the caller's store.
    """
    try:
        header = envelope["header"]
        ct = _b64d(envelope["ciphertext"])
        sig = bytes.fromhex(envelope["signature"])
    except Exception as exc:
        raise E2EEError("malformed envelope") from exc
    if header.get("v") != 1 or header.get("mode") not in ("ephemeral", "static"):
        raise E2EEError("unsupported envelope version/mode")
    if header.get("recipient_pubkey") != recipient.pubkey_hex:
        raise E2EEError("envelope not addressed to this recipient key")
    sender_pub_hex = str(header.get("sender_pubkey", "")).lower()
    if expected_sender_pubkey_hex and sender_pub_hex != expected_sender_pubkey_hex.lower():
        raise E2EEError("sender pubkey does not match pinned key")
    if max_age_seconds is not None:
        now = _now if _now is not None else int(time.time())
        if abs(now - int(header.get("timestamp", 0))) > max_age_seconds:
            raise E2EEError("envelope timestamp outside accepted window (replay?)")
    aad = canonical_json(header).encode()
    if not ed25519_verify(_hex32(sender_pub_hex, "sender pubkey"),
                          aad + b"." + envelope["ciphertext"].encode(), sig):
        raise E2EEError("Ed25519 signature verification failed (422)")
    recipient_x_priv = ed25519_priv_to_x25519(recipient.seed)
    recipient_x_pub = ed25519_pub_to_x25519(ed25519_public(recipient.seed))
    if header["mode"] == "ephemeral":
        eph_pub = _hex32(str(header.get("ephemeral_pubkey") or ""), "ephemeral pubkey")
        shared = x25519(recipient_x_priv, eph_pub)
        salt = eph_pub + recipient_x_pub
    else:
        sender_x_pub = ed25519_pub_to_x25519(_hex32(sender_pub_hex, "sender pubkey"))
        shared = x25519(recipient_x_priv, sender_x_pub)
        salt = sender_x_pub + recipient_x_pub
    nonce = bytes.fromhex(str(header.get("nonce", "")))
    key = _session_key(shared, str(header["from"]), str(header["to"]),
                       header["mode"], int(header.get("harmonic_constant", 428)), salt)
    return chacha20poly1305_decrypt(key, nonce, ct, aad)
