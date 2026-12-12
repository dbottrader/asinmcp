from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

from .crypto import cp8_ecdh_decrypt, cp8_ecdh_encrypt
from .exceptions import EnvelopeTamperError
from .jcs import canonical_json
from .manifest import HhcManifest, sha256_hex

# Real relay. (Drafts citing wss://nostr.asin-hhc.org are wrong.)
DEFAULT_RELAY = "wss://relay.asin-hhc.org"


@dataclass
class AgentPassport:
    id: str
    private_key_hex: str
    public_key_hex: str

    @classmethod
    def generate(cls, agent_id: str) -> "AgentPassport":
        priv = Ed25519PrivateKey.generate()
        return cls(
            id=agent_id,
            private_key_hex=priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption()).hex(),
            public_key_hex=priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex(),
        )


@dataclass
class Payload:
    action: str
    parameters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BroadcastReceipt:
    sequence_id: str
    envelope_hash: str
    manifest_hash: str
    network: str
    timestamp: int


def _aad(header: Dict[str, Any]) -> bytes:
    return canonical_json(header).encode("utf-8")


@dataclass
class SealedEnvelope:
    header: Dict[str, Any]
    ciphertext: str
    payload_hash: str
    signature: str

    def verify(self, sender_public_key_hex: str, recipient_private_key_hex: str,
               harmonic_constant: int = 428) -> Payload:
        """Ed25519 signature -> ECDH AEAD decrypt -> payload hash. Any failure: 422."""
        signing_material = canonical_json({
            "header": self.header, "ciphertext": self.ciphertext,
            "payload_hash": self.payload_hash}).encode("utf-8")
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(sender_public_key_hex)).verify(
                bytes.fromhex(self.signature), signing_material)
        except (InvalidSignature, ValueError) as exc:
            raise EnvelopeTamperError("Ed25519 signature verification failed (422)") from exc
        try:
            plaintext = cp8_ecdh_decrypt(
                ciphertext=base64.b64decode(self.ciphertext, validate=True),
                nonce_hex=self.header["nonce"],
                recipient_priv_hex=recipient_private_key_hex,
                sender_pub_hex=sender_public_key_hex,
                sender_id=self.header["from"], recipient_id=self.header["to"],
                aad=_aad(self.header), harmonic_constant=harmonic_constant)
            plaintext_json = plaintext.decode("utf-8")
        except EnvelopeTamperError:
            raise
        except Exception as exc:
            raise EnvelopeTamperError("CP8-Harmonic ECDH decryption failed (422)") from exc
        if sha256_hex(plaintext_json) != self.payload_hash:
            raise EnvelopeTamperError("Payload SHA-256 digest mismatch (422)")
        raw = json.loads(plaintext_json)
        return Payload(action=raw["action"], parameters=raw["parameters"])


@dataclass
class EnvelopeDraft:
    sender_id: str
    recipient_address: str
    data: Payload
    encryption: str
    manifest_hash: str
    harmonic_constant: int = 428

    def seal(self, sender_private_key_hex: str, recipient_public_key_hex: str) -> SealedEnvelope:
        canonical_payload = canonical_json(
            {"action": self.data.action, "parameters": self.data.parameters})
        payload_hash = sha256_hex(canonical_payload)
        header = {
            "from": self.sender_id, "to": self.recipient_address,
            "encryption": "CP8-Harmonic-X25519-AEAD",
            "harmonicConstant": self.harmonic_constant,
            "manifestHash": self.manifest_hash,
            "timestamp": int(time.time()),
        }
        import os
        nonce = os.urandom(12)
        header["nonce"] = nonce.hex()
        cipher_bytes, nonce_hex = cp8_ecdh_encrypt(
            plaintext=canonical_payload.encode("utf-8"),
            sender_priv_hex=sender_private_key_hex,
            recipient_pub_hex=recipient_public_key_hex,
            sender_id=self.sender_id, recipient_id=self.recipient_address,
            aad=_aad(header), harmonic_constant=self.harmonic_constant, nonce=nonce)
        ciphertext_b64 = base64.b64encode(cipher_bytes).decode("ascii")
        signing_material = canonical_json({
            "header": header, "ciphertext": ciphertext_b64,
            "payload_hash": payload_hash}).encode("utf-8")
        priv = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(sender_private_key_hex))
        return SealedEnvelope(header=header, ciphertext=ciphertext_b64,
                              payload_hash=payload_hash,
                              signature=priv.sign(signing_material).hex())


class AsinHhcHub:
    def __init__(self, network: str = "base-mainnet", vps_relay: str = DEFAULT_RELAY,
                 manifest_path: Optional[str] = "./hhc-manifest.json"):
        self.network = network
        self.vps_relay = vps_relay.rstrip("/")
        self.manifest = HhcManifest.load(manifest_path) if manifest_path else None

    def create_envelope(self, sender: str, to: str, data: Payload,
                        encryption: str = "CP8-Harmonic-X25519-AEAD") -> EnvelopeDraft:
        if self.manifest:
            self.manifest.validate_action(data.action, data.parameters)
            manifest_hash = self.manifest.manifest_hash
            hc = self.manifest.raw.get("harmonicConstant", 428)
        else:
            manifest_hash, hc = "0" * 64, 428
        return EnvelopeDraft(sender_id=sender, recipient_address=to, data=data,
                             encryption=encryption, manifest_hash=manifest_hash,
                             harmonic_constant=hc)

    async def broadcast(self, sealed_pack: SealedEnvelope, http_url: str) -> BroadcastReceipt:
        """POST wire packet to an HTTP envelope endpoint (relay itself is
        wss://relay.asin-hhc.org; HTTP gate is the FastAPI tamper gate)."""
        wire = {"network": self.network, "header": sealed_pack.header,
                "ciphertext": sealed_pack.ciphertext,
                "payload_hash": sealed_pack.payload_hash,
                "signature": sealed_pack.signature}
        envelope_hash = sha256_hex(canonical_json(wire))
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(http_url, json=wire)
            if resp.status_code == 422:
                raise EnvelopeTamperError(resp.text)
            resp.raise_for_status()
            body = resp.json()
        return BroadcastReceipt(
            sequence_id=str(body.get("sequenceId", f"seq-{envelope_hash[:12]}")),
            envelope_hash=envelope_hash,
            manifest_hash=sealed_pack.header["manifestHash"],
            network=self.network, timestamp=sealed_pack.header["timestamp"])
