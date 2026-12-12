"""X25519 ECDH E2E encryption for asin_hhc_core.

Ed25519 identity keys are birationally mapped to X25519 (same math as
Signal/age/libsodium crypto_sign_ed25519_pk_to_curve25519), ECDH shared
secret is expanded with HKDF-SHA256 bound to sender/recipient/harmonic
constant, and payloads are sealed with ChaCha20-Poly1305 AEAD.

NOT the unauthenticated HMAC-keystream XOR from earlier drafts: AEAD tag
failure = tamper = EnvelopeTamperError (422). Relay sees ciphertext only.
"""
from __future__ import annotations

import hashlib
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.x25519 import (
    X25519PrivateKey,
    X25519PublicKey,
)
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .exceptions import EnvelopeTamperError

_P = 2**255 - 19


def ed25519_priv_to_x25519(ed_priv_hex: str) -> X25519PrivateKey:
    seed = bytes.fromhex(ed_priv_hex)
    if len(seed) != 32:
        raise ValueError("Ed25519 private key must be 32 bytes (64 hex chars)")
    h = bytearray(hashlib.sha512(seed).digest()[:32])
    h[0] &= 248
    h[31] &= 127
    h[31] |= 64
    return X25519PrivateKey.from_private_bytes(bytes(h))


def ed25519_pub_to_x25519(ed_pub_hex: str) -> X25519PublicKey:
    pub = bytes.fromhex(ed_pub_hex)
    if len(pub) != 32:
        raise ValueError("Ed25519 public key must be 32 bytes (64 hex chars)")
    y_bytes = bytearray(pub)
    y_bytes[31] &= 0x7F
    y = int.from_bytes(y_bytes, "little") % _P
    if (1 - y) % _P == 0:
        raise ValueError("Ed25519 public key maps to point at infinity")
    u = ((1 + y) % _P) * pow((1 - y) % _P, _P - 2, _P) % _P
    return X25519PublicKey.from_public_bytes(u.to_bytes(32, "little"))


def derive_session_key(shared_secret: bytes, sender_id: str, recipient_id: str,
                       harmonic_constant: int, nonce: bytes) -> bytes:
    info = f"ASIN-HHC-CP8-v1|{sender_id}|{recipient_id}|{harmonic_constant}".encode()
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=nonce, info=info).derive(shared_secret)


def _shared(priv_hex: str, pub_hex: str) -> bytes:
    secret = ed25519_priv_to_x25519(priv_hex).exchange(ed25519_pub_to_x25519(pub_hex))
    if secret == b"\x00" * 32:
        raise EnvelopeTamperError("ECDH produced all-zero shared secret (422)")
    return secret


def cp8_ecdh_encrypt(plaintext: bytes, sender_priv_hex: str, recipient_pub_hex: str,
                     sender_id: str, recipient_id: str, aad: bytes,
                     harmonic_constant: int = 428, nonce: bytes | None = None) -> tuple[bytes, str]:
    """Returns (ciphertext_with_tag, nonce_hex). AAD binds the signed header."""
    nonce = nonce or os.urandom(12)
    key = derive_session_key(_shared(sender_priv_hex, recipient_pub_hex),
                             sender_id, recipient_id, harmonic_constant, nonce)
    return ChaCha20Poly1305(key).encrypt(nonce, plaintext, aad), nonce.hex()


def cp8_ecdh_decrypt(ciphertext: bytes, nonce_hex: str, recipient_priv_hex: str,
                     sender_pub_hex: str, sender_id: str, recipient_id: str,
                     aad: bytes, harmonic_constant: int = 428) -> bytes:
    nonce = bytes.fromhex(nonce_hex)
    if len(nonce) != 12:
        raise EnvelopeTamperError("Invalid nonce length (422)")
    key = derive_session_key(_shared(recipient_priv_hex, sender_pub_hex),
                             sender_id, recipient_id, harmonic_constant, nonce)
    try:
        return ChaCha20Poly1305(key).decrypt(nonce, ciphertext, aad)
    except InvalidTag as exc:
        raise EnvelopeTamperError("AEAD authentication failed — tampered ciphertext (422)") from exc
