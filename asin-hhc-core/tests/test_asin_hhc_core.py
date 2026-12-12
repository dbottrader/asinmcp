import base64
import json
import time

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from asin_hhc_core import (
    DEFAULT_RELAY,
    AgentPassport,
    AsinHhcHub,
    EnvelopeTamperError,
    HhcManifest,
    ManifestValidationError,
    Payload,
    canonical_json,
    sha256_hex,
)
from asin_hhc_core.server import TamperGateVerifier, attach_tamper_exception_handler

SENDER = "did:hhc:base:cp8-worker-01"
RECIPIENT = "did:hhc:base:verifier"


@pytest.fixture
def manifest_file(tmp_path):
    import pathlib
    src = pathlib.Path(__file__).parent.parent / "hhc-manifest.json"
    path = tmp_path / "hhc-manifest.json"
    path.write_text(src.read_text())
    return str(path)


@pytest.fixture
def parties():
    return AgentPassport.generate(SENDER), AgentPassport.generate(RECIPIENT)


def seal(hub, sender, recipient, seed=428111432):
    draft = hub.create_envelope(
        sender=sender.id, to=recipient.id,
        data=Payload(action="execute_deterministic_compute",
                     parameters={"routine": "metatron_canvas_sha256", "seed": seed}))
    return draft.seal(sender.private_key_hex, recipient.public_key_hex)


def test_relay_is_real():
    assert DEFAULT_RELAY == "wss://relay.asin-hhc.org"


def test_jcs_parity_vectors():
    obj = {"z": 1, "a": {"seed": 428111432, "harmonic": 428}, "m": [3, 1, 2]}
    assert canonical_json(obj) == '{"a":{"harmonic":428,"seed":428111432},"m":[3,1,2],"z":1}'
    # RFC 8785 float rules (ECMAScript Number::toString)
    assert canonical_json({"x": -0.0}) == '{"x":0}'
    assert canonical_json({"x": 1e21}) == '{"x":1e+21}'
    assert canonical_json({"x": 1e-7}) == '{"x":1e-7}'
    assert canonical_json({"x": 0.000001}) == '{"x":0.000001}'
    assert canonical_json({"x": 333333333.33333329}) == '{"x":333333333.3333333}'
    assert canonical_json({"x": 4.50}) == '{"x":4.5}'
    # UTF-16 code-unit key sort: U+10000 (surrogates D800 DC00) sorts before U+E000
    assert canonical_json({"\ue000": 1, "\U00010000": 2}) == '{"\U00010000":2,"\ue000":1}'
    assert canonical_json({"s": 'a"b\\c\nde'}) == '{"s":"a\\"b\\\\c\\nd\\u0001e"}'
    assert sha256_hex(canonical_json(obj)) == sha256_hex(
        '{"a":{"harmonic":428,"seed":428111432},"m":[3,1,2],"z":1}')


def test_roundtrip_ecdh_aead(manifest_file, parties):
    sender, recipient = parties
    hub = AsinHhcHub(manifest_path=manifest_file)
    sealed = seal(hub, sender, recipient)
    assert sealed.header["encryption"] == "CP8-Harmonic-X25519-AEAD"
    # Relay sees no plaintext
    assert b"metatron" not in base64.b64decode(sealed.ciphertext)
    verified = sealed.verify(sender.public_key_hex, recipient.private_key_hex)
    assert verified.action == "execute_deterministic_compute"
    assert verified.parameters["seed"] == 428111432


def test_wrong_recipient_cannot_decrypt(manifest_file, parties):
    sender, recipient = parties
    eve = AgentPassport.generate("did:hhc:base:eve")
    hub = AsinHhcHub(manifest_path=manifest_file)
    sealed = seal(hub, sender, recipient)
    with pytest.raises(EnvelopeTamperError):
        sealed.verify(sender.public_key_hex, eve.private_key_hex)


def test_ciphertext_bitflip_422(manifest_file, parties):
    sender, recipient = parties
    hub = AsinHhcHub(manifest_path=manifest_file)
    sealed = seal(hub, sender, recipient)
    raw = bytearray(base64.b64decode(sealed.ciphertext))
    raw[0] ^= 0xFF
    sealed.ciphertext = base64.b64encode(bytes(raw)).decode()
    with pytest.raises(EnvelopeTamperError) as e:
        sealed.verify(sender.public_key_hex, recipient.private_key_hex)
    assert e.value.status_code == 422


def test_nonce_tamper_422(manifest_file, parties):
    sender, recipient = parties
    hub = AsinHhcHub(manifest_path=manifest_file)
    sealed = seal(hub, sender, recipient)
    sealed.header["nonce"] = "00" * 12
    with pytest.raises(EnvelopeTamperError):
        sealed.verify(sender.public_key_hex, recipient.private_key_hex)


def test_undeclared_tool_and_nested_schema(manifest_file):
    hub = AsinHhcHub(manifest_path=manifest_file)
    with pytest.raises(ManifestValidationError):
        hub.create_envelope(sender=SENDER, to=RECIPIENT,
                            data=Payload(action="unauthorized_shell_exec", parameters={}))
    # Nested additionalProperties:false — unexpected parameter key rejected
    with pytest.raises(ManifestValidationError):
        hub.create_envelope(sender=SENDER, to=RECIPIENT, data=Payload(
            action="execute_deterministic_compute",
            parameters={"seed": 1, "shell": "rm -rf /"}))
    # Wrong nested type rejected
    with pytest.raises(ManifestValidationError):
        hub.create_envelope(sender=SENDER, to=RECIPIENT, data=Payload(
            action="execute_deterministic_compute", parameters={"seed": "428"}))


def make_client(manifest_file, sender, recipient):
    manifest = HhcManifest.load(manifest_file)
    app = FastAPI()
    attach_tamper_exception_handler(app)
    verifier = TamperGateVerifier(
        manifest=manifest,
        passport_resolver=lambda did: sender.public_key_hex if did == sender.id else None,
        recipient_private_key_hex=recipient.private_key_hex)

    @app.post("/v1/envelopes")
    async def receive(payload: Payload = Depends(verifier)):
        return {"status": "ACCEPTED", "action": payload.action}

    return TestClient(app, raise_server_exceptions=False)


def wire(sealed):
    return {"network": "base-mainnet", "header": sealed.header,
            "ciphertext": sealed.ciphertext, "payload_hash": sealed.payload_hash,
            "signature": sealed.signature}


def test_fastapi_gate_replay_and_drift(manifest_file, parties):
    sender, recipient = parties
    hub = AsinHhcHub(manifest_path=manifest_file)
    client = make_client(manifest_file, sender, recipient)
    packet = wire(seal(hub, sender, recipient))
    r1 = client.post("/v1/envelopes", json=packet)
    assert r1.status_code == 200 and r1.json()["status"] == "ACCEPTED"
    r2 = client.post("/v1/envelopes", json=packet)
    assert r2.status_code == 422 and "replay" in r2.json()["detail"].lower()
    # Drift: stale timestamp (re-signed so only drift can reject)
    stale = seal(hub, sender, recipient)
    stale.header["timestamp"] = int(time.time()) - 60
    # re-sign over mutated header via fresh seal path is complex; drift check
    # runs before signature verify in the gate, so 422 either way — assert drift msg
    r3 = client.post("/v1/envelopes", json=wire(stale))
    assert r3.status_code == 422 and "drift" in r3.json()["detail"].lower()


def test_manifest_hash_mismatch_422(manifest_file, parties):
    sender, recipient = parties
    hub = AsinHhcHub(manifest_path=manifest_file)
    client = make_client(manifest_file, sender, recipient)
    packet = wire(seal(hub, sender, recipient))
    packet["header"]["manifestHash"] = "0" * 64
    r = client.post("/v1/envelopes", json=packet)
    assert r.status_code == 422 and "manifest" in r.json()["detail"].lower()


def test_unknown_passport_422(manifest_file, parties):
    sender, recipient = parties
    hub = AsinHhcHub(manifest_path=manifest_file)
    client = make_client(manifest_file, sender, recipient)
    packet = wire(seal(hub, sender, recipient))
    packet["header"]["from"] = "did:hhc:base:unknown"
    r = client.post("/v1/envelopes", json=packet)
    assert r.status_code == 422
