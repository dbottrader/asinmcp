"""E2EE v1 tests: RFC vectors, roundtrip, tamper, cross-language vector.

Run: PYTHONPATH=src python3 -m pytest tests/test_e2ee.py
 or: PYTHONPATH=src python3 tests/test_e2ee.py
"""
import base64
import copy
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from asin_hhc_comms.e2ee import (  # noqa: E402
    E2EEError, E2EEIdentity, chacha20poly1305_decrypt,
    chacha20poly1305_encrypt, decrypt, ed25519_pub_to_x25519,
    ed25519_public, ed25519_sign, ed25519_verify, encrypt, x25519,
    x25519_public,
)

# Deterministic vector shared with js/test-e2ee.mjs — both must reproduce.
VECTOR = {
    "header": {
        "v": 1,
        "alg": "X25519-ECDH+HKDF-SHA256+ChaCha20-Poly1305+Ed25519",
        "mode": "ephemeral", "from": "alice", "to": "bob",
        "sender_pubkey": "d04ab232742bb4ab3a1368bd4615e4e6d0224ab71a016baf8520a332c9778737",
        "recipient_pubkey": "a09aa5f47a6759802ff955f8dc2d2a14a5c99d23be97f864127ff9383455a4f0",
        "ephemeral_pubkey": "7b0d47d93427f8311160781c7c733fd89f88970aef490d8aa0ee19a4cb8a1b14",
        "nonce": "040404040404040404040404", "harmonic_constant": 428,
        "seq": 7, "timestamp": 1765512000,
    },
    "ciphertext": "vnDIIsv7Y39Zti7jT1nIMSdD9kqs20I534eAJG4=",
    "signature": "65a39c6137c6e88384b0285017175f17d18420d9d699f662f1784a6a9cce2e4c532588e89a86818cee8c54cebbad685efdadb259b0d78d20206790bd6a04e302",
}
ALICE = E2EEIdentity("11" * 32)
BOB = E2EEIdentity("22" * 32)


def _expect_fail(fn, label):
    try:
        fn()
    except E2EEError:
        return
    raise AssertionError(f"{label}: expected E2EEError")


def test_rfc8032_ed25519():
    seed = bytes.fromhex(
        "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    assert ed25519_public(seed).hex() == \
        "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    sig = ed25519_sign(seed, b"")
    assert sig.hex() == (
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
        "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
    assert ed25519_verify(ed25519_public(seed), b"", sig)
    assert not ed25519_verify(ed25519_public(seed), b"x", sig)


def test_rfc8439_aead():
    key = bytes.fromhex(
        "808182838485868788898a8b8c8d8e8f909192939495969798999a9b9c9d9e9f")
    nonce = bytes.fromhex("070000004041424344454647")
    aad = bytes.fromhex("50515253c0c1c2c3c4c5c6c7")
    pt = (b"Ladies and Gentlemen of the class of '99: If I could offer you "
          b"only one tip for the future, sunscreen would be it.")
    ct = chacha20poly1305_encrypt(key, nonce, pt, aad)
    assert ct.hex().endswith("1ae10b594f09e26a7e902ecbd0600691")
    assert chacha20poly1305_decrypt(key, nonce, ct, aad) == pt
    bad = bytearray(ct); bad[0] ^= 1
    _expect_fail(lambda: chacha20poly1305_decrypt(key, nonce, bytes(bad), aad),
                 "aead tamper")


def test_x25519_and_conversion():
    a, b = bytes.fromhex("a5" * 32), bytes.fromhex("e6" * 32)
    assert x25519(a, x25519_public(b)) == x25519(b, x25519_public(a))
    _expect_fail(lambda: x25519(a, b"\x00" * 32), "small-order")
    # Converted pub must equal X25519 pub of converted priv (checked vs
    # `cryptography` during development; identity holds by construction).
    from asin_hhc_comms.e2ee import ed25519_priv_to_x25519
    for seed in (b"\x11" * 32, bytes(range(32))):
        assert ed25519_pub_to_x25519(ed25519_public(seed)) == \
            x25519_public(ed25519_priv_to_x25519(seed))
    _expect_fail(lambda: ed25519_pub_to_x25519((1).to_bytes(32, "little")),
                 "y=1")


def test_roundtrip_and_tamper():
    for mode in ("ephemeral", "static"):
        env = encrypt(b"hello lattice", sender=ALICE, sender_id="alice",
                      recipient_id="bob",
                      recipient_pubkey_hex=BOB.pubkey_hex, mode=mode)
        assert decrypt(env, recipient=BOB,
                       expected_sender_pubkey_hex=ALICE.pubkey_hex) \
            == b"hello lattice"
        bad = copy.deepcopy(env)
        raw = bytearray(base64.b64decode(bad["ciphertext"])); raw[0] ^= 1
        bad["ciphertext"] = base64.b64encode(bytes(raw)).decode()
        _expect_fail(lambda: decrypt(bad, recipient=BOB), f"{mode} ct tamper")
        bad2 = copy.deepcopy(env)
        bad2["header"]["to"] = "mallory"
        _expect_fail(lambda: decrypt(bad2, recipient=BOB), f"{mode} aad tamper")
        _expect_fail(
            lambda: decrypt(env, recipient=ALICE), f"{mode} wrong recipient")
        _expect_fail(
            lambda: decrypt(env, recipient=BOB,
                            expected_sender_pubkey_hex=BOB.pubkey_hex),
            f"{mode} pinned sender")


def test_cross_language_vector():
    env = encrypt(b"hello lattice", sender=ALICE, sender_id="alice",
                  recipient_id="bob", recipient_pubkey_hex=BOB.pubkey_hex,
                  mode="ephemeral", seq=7,
                  _ephemeral_priv=bytes.fromhex("33" * 32),
                  _nonce=bytes.fromhex("04" * 12), _timestamp=1765512000)
    assert env == VECTOR
    assert decrypt(VECTOR, recipient=BOB, _now=1765512000) == b"hello lattice"
    _expect_fail(lambda: decrypt(VECTOR, recipient=BOB, _now=1765512000 + 301),
                 "replay window")


if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn(); print(f"PASS {name}")
    print("ALL PASS")
