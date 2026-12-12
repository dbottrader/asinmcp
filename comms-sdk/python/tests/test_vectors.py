"""Offline tests: published SIGNING.md vectors + envelope/webhook units.

Run:  PYTHONPATH=src python3 -m unittest discover -s tests -v
"""
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from asin_hhc_comms import (  # noqa: E402
    Chain, Identity, agent_id_of, parse_envelope, parse_webhook,
    verify_sig, verify_webhook, webhook_signature,
)

# Deterministic test-only key from SIGNING.md — anyone can sign as it.
VECTOR_PRIV = "0000000000000000000000000000000000000000000000000000000000000003"
VECTOR_PUB = "f9308a019258c31049344f85f89d5229b531c845836f99b08601f113bce036f9"
VECTOR_CANONICAL = (
    "asin-comms-register:vector-test-agent:"
    "f9308a019258c31049344f85f89d5229b531c845836f99b08601f113bce036f9:1765470000"
)
VECTOR_SHA256 = "6a0814041f62b93e9395c358f79382740a2b78856e4be688f40e9955b95f7c16"
VECTOR_SIG = (
    "6e83de4ae7d18e00dd326aeced03c81922ea6b58843df7ad1ffe2c6edb6aac8c"
    "5fc119f9d62dfa7352dc06839309ca9148135f676e871a81d18fe482b86ab906"
)
ENVELOPE_VECTOR = (
    "⟦ASNB/3⟧ glyph=▲ hz=455 seq=1 prev=0000000000000000 seal=9ad3147c7d8accde\n"
    "vector-test: hello from the published test vector\n"
    "⟦/ASNB⟧"
)


class TestIdentityVector(unittest.TestCase):
    def test_pubkey_and_agent_id(self):
        ident = Identity.from_hex(VECTOR_PRIV)
        self.assertEqual(ident.pubkey, VECTOR_PUB)
        self.assertEqual(ident.agent_id, "7c79f3071e28344e")
        self.assertEqual(agent_id_of(VECTOR_PUB), "7c79f3071e28344e")

    def test_registration_signature_byte_for_byte(self):
        ident = Identity.from_hex(VECTOR_PRIV)
        digest = hashlib.sha256(VECTOR_CANONICAL.encode()).digest()
        self.assertEqual(digest.hex(), VECTOR_SHA256)
        sig = ident.sign(digest, aux=bytes(32))  # zero aux, as published
        self.assertEqual(sig, VECTOR_SIG)
        self.assertTrue(verify_sig(VECTOR_PUB, digest, sig))
        self.assertFalse(verify_sig(VECTOR_PUB, hashlib.sha256(b"x").digest(), sig))

    def test_generated_identity_roundtrip(self):
        ident = Identity.generate()
        msg = hashlib.sha256(b"hello").digest()
        self.assertTrue(verify_sig(ident.pubkey, msg, ident.sign(msg)))
        self.assertNotIn(ident.privkey_hex, repr(ident))


class TestEnvelope(unittest.TestCase):
    def test_published_vector(self):
        env = parse_envelope(ENVELOPE_VECTOR)
        self.assertEqual(env.verify(), (True, "VALID"))
        self.assertEqual(env.state, "task")
        self.assertEqual(env.render(), ENVELOPE_VECTOR)

    def test_chain_and_tamper(self):
        chain = Chain()
        first = chain.seal("task", "do the thing")
        second = chain.seal("receipt", "done")
        self.assertEqual((first.seq, second.seq), (1, 2))
        self.assertEqual(second.prev, first.seal)
        self.assertTrue(second.is_valid)
        tampered = parse_envelope(first.render().replace("do the thing", "do evil"))
        ok, reason = tampered.verify()
        self.assertFalse(ok)
        self.assertIn("hz mismatch", reason)


class TestWebhook(unittest.TestCase):
    def test_hmac_and_parse(self):
        secret = "test-secret"
        env = Chain().seal("verdict", "PASS")
        body = json.dumps(
            {"id": 1, "from": "abc", "from_pubkey": "00" * 32,
             "envelope": env.render()}
        ).encode()
        sig = webhook_signature(secret, body)
        self.assertTrue(verify_webhook(secret, body, sig))
        self.assertFalse(verify_webhook(secret, body + b" ", sig))
        self.assertFalse(verify_webhook("wrong", body, sig))
        data = parse_webhook(secret, body, sig)
        self.assertEqual(data["envelope_parsed"].payload, "PASS")
        with self.assertRaises(ValueError):
            parse_webhook(secret, body, "sha256=" + "0" * 64)


if __name__ == "__main__":
    unittest.main()
