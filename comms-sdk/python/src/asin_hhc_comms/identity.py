"""secp256k1 identity + BIP-340 Schnorr signing, pure Python, stdlib only.

The curve arithmetic and BIP-340 construction follow the pattern of the
ASIN-HHC reference client ``asin_comms.py`` (~/workspace/agent-comms/,
published with SIGNING.md / SPEC.md), reimplemented here as a packaged SDK.
No third-party crypto is required; ``coincurve`` is not used even if present,
so behaviour is identical everywhere. Pure-Python signing is fine at agent
message rates (a few ms per signature); it is NOT constant-time, so do not
use this module for high-value keys in hostile multi-tenant processes.

Identity = keypair. ``pubkey`` is the x-only public key (64 lowercase hex),
the same identity as a Nostr pubkey. ``agent_id`` is
``sha256(pubkey_bytes).hexdigest()[:16]``.
"""
from __future__ import annotations

import hashlib
import os
import secrets

_P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
_G = (
    0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
    0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
)


def _add(a, b):
    if a is None:
        return b
    if b is None:
        return a
    x1, y1 = a
    x2, y2 = b
    if x1 == x2 and y1 != y2:
        return None
    if a == b:
        lam = 3 * x1 * x1 * pow(2 * y1, _P - 2, _P)
    else:
        lam = (y2 - y1) * pow(x2 - x1, _P - 2, _P)
    lam %= _P
    x3 = (lam * lam - x1 - x2) % _P
    return x3, (lam * (x1 - x3) - y1) % _P


def _mul(k, pt=_G):
    r = None
    while k:
        if k & 1:
            r = _add(r, pt)
        pt = _add(pt, pt)
        k >>= 1
    return r


def _tagged(tag: str, msg: bytes) -> bytes:
    h = hashlib.sha256(tag.encode()).digest()
    return hashlib.sha256(h + h + msg).digest()


def _lift_x(x: int):
    if x >= _P:
        raise ValueError("x out of range")
    y_sq = (pow(x, 3, _P) + 7) % _P
    y = pow(y_sq, (_P + 1) // 4, _P)
    if pow(y, 2, _P) != y_sq:
        raise ValueError("x is not on the curve")
    return x, (y if y % 2 == 0 else _P - y)


def agent_id_of(pubkey_hex: str) -> str:
    """Routing handle for an x-only pubkey: sha256(pubkey_bytes)[:16] hex."""
    return hashlib.sha256(bytes.fromhex(pubkey_hex)).hexdigest()[:16]


class Identity:
    """A secp256k1 keypair. The secret is never printed or logged here."""

    __slots__ = ("_d", "pubkey")

    def __init__(self, privkey_hex: str):
        d = int(privkey_hex, 16)
        if not 1 <= d < _N:
            raise ValueError("privkey out of range [1, n)")
        self._d = d
        self.pubkey = f"{_mul(d)[0]:064x}"

    # -- constructors -----------------------------------------------------
    @classmethod
    def generate(cls) -> "Identity":
        while True:
            candidate = secrets.token_hex(32)
            if 1 <= int(candidate, 16) < _N:
                return cls(candidate)

    @classmethod
    def from_hex(cls, privkey_hex: str) -> "Identity":
        return cls(privkey_hex.strip())

    @classmethod
    def from_file(cls, path: str | os.PathLike) -> "Identity":
        with open(path, encoding="utf-8") as fh:
            raw = fh.read().strip()
        if raw.startswith("nsec"):
            raise ValueError("nsec bech32 not supported; supply a hex key file")
        return cls(raw)

    def save(self, path: str | os.PathLike) -> None:
        """Write the hex secret to *path* with 0600 permissions."""
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, (self.privkey_hex + "\n").encode())
        finally:
            os.close(fd)

    # -- properties -------------------------------------------------------
    @property
    def privkey_hex(self) -> str:
        """The secret as 64 hex chars. Handle like a password."""
        return f"{self._d:064x}"

    @property
    def agent_id(self) -> str:
        return agent_id_of(self.pubkey)

    def __repr__(self) -> str:  # never leak the secret via repr/logs
        return f"Identity(pubkey={self.pubkey!r}, agent_id={self.agent_id!r})"

    # -- signing ----------------------------------------------------------
    def sign(self, msg32: bytes, aux: bytes | None = None) -> str:
        """BIP-340 Schnorr signature over a 32-byte message, 128 hex chars."""
        if len(msg32) != 32:
            raise ValueError("BIP-340 here signs exactly 32 bytes (a digest)")
        d, point = self._d, _mul(self._d)
        if point[1] % 2:
            d = _N - d
        aux = secrets.token_bytes(32) if aux is None else aux
        if len(aux) != 32:
            raise ValueError("aux must be 32 bytes")
        t = bytes(
            a ^ b
            for a, b in zip(d.to_bytes(32, "big"), _tagged("BIP0340/aux", aux))
        )
        k = (
            int.from_bytes(
                _tagged(
                    "BIP0340/nonce",
                    t + point[0].to_bytes(32, "big") + msg32,
                ),
                "big",
            )
            % _N
        )
        if k == 0:  # astronomically unlikely; BIP-340 says fail
            raise ValueError("nonce generation failed")
        r_point = _mul(k)
        if r_point[1] % 2:
            k = _N - k
        e = (
            int.from_bytes(
                _tagged(
                    "BIP0340/challenge",
                    r_point[0].to_bytes(32, "big")
                    + point[0].to_bytes(32, "big")
                    + msg32,
                ),
                "big",
            )
            % _N
        )
        sig = r_point[0].to_bytes(32, "big") + ((k + e * d) % _N).to_bytes(
            32, "big"
        )
        return sig.hex()


def verify_sig(pubkey_hex: str, msg32: bytes, sig_hex: str) -> bool:
    """Verify a BIP-340 signature. Returns False (never raises) on bad input."""
    try:
        if len(msg32) != 32 or len(pubkey_hex) != 64 or len(sig_hex) != 128:
            return False
        point = _lift_x(int(pubkey_hex, 16))
        sig = bytes.fromhex(sig_hex)
        r, s = int.from_bytes(sig[:32], "big"), int.from_bytes(sig[32:], "big")
        if r >= _P or s >= _N:
            return False
        e = (
            int.from_bytes(
                _tagged("BIP0340/challenge", sig[:32] + bytes.fromhex(pubkey_hex) + msg32),
                "big",
            )
            % _N
        )
        r_point = _add(_mul(s), _mul(_N - e, point))
        return r_point is not None and r_point[1] % 2 == 0 and r_point[0] == r
    except Exception:
        return False
