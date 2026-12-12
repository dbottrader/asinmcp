"""FastAPI 422 tamper gate: manifest lock, ±drift window, replay cache,
passport resolution, Ed25519+ECDH-AEAD verify, jsonschema tool validation."""
from __future__ import annotations

import time
from collections import OrderedDict
from typing import Any, Callable, Dict, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .comms import Payload, SealedEnvelope
from .exceptions import EnvelopeTamperError, ManifestValidationError
from .jcs import canonical_json
from .manifest import HhcManifest, sha256_hex


class WirePacketModel(BaseModel):
    network: str
    header: Dict[str, Any]
    ciphertext: str
    payload_hash: str = Field(..., pattern=r"^[a-f0-9]{64}$")
    signature: str = Field(..., pattern=r"^[a-f0-9]{128}$")


class ReplayGuard:
    """Bounded replay cache. Check first, record ONLY after successful
    verification — recording pre-verify (as in earlier drafts) lets an
    attacker poison the cache with a victim's envelope hash (DoS)."""

    def __init__(self, max_entries: int = 10_000):
        self.max_entries = max_entries
        self._seen: OrderedDict[str, int] = OrderedDict()

    def check(self, envelope_hash: str, timestamp_sec: int, max_drift_ms: int) -> None:
        now_ms = int(time.time() * 1000)
        if abs(now_ms - timestamp_sec * 1000) > max_drift_ms:
            raise EnvelopeTamperError(
                f"Timestamp drift exceeded {max_drift_ms}ms tolerance (422)")
        # Prune entries older than the drift window (can't replay legally anyway).
        cutoff = now_ms - max_drift_ms
        while self._seen and next(iter(self._seen.values())) < cutoff:
            self._seen.popitem(last=False)
        if envelope_hash in self._seen:
            raise EnvelopeTamperError("Duplicate envelope replay detected (422)")

    def record(self, envelope_hash: str) -> None:
        self._seen[envelope_hash] = int(time.time() * 1000)
        while len(self._seen) > self.max_entries:
            self._seen.popitem(last=False)


class TamperGateVerifier:
    def __init__(self, manifest: HhcManifest,
                 passport_resolver: Callable[[str], Optional[str]],
                 recipient_private_key_hex: str):
        self.manifest = manifest
        self.passport_resolver = passport_resolver
        self.recipient_private_key_hex = recipient_private_key_hex
        self.replay_guard = ReplayGuard()
        self.max_drift_ms = manifest.raw.get("determinism", {}).get("maxDriftToleranceMs", 5000)
        self.harmonic_constant = manifest.raw.get("harmonicConstant", 428)

    async def __call__(self, packet: WirePacketModel) -> Payload:
        if packet.header.get("manifestHash") != self.manifest.manifest_hash:
            raise EnvelopeTamperError("Manifest hash mismatch against active hhc-manifest.json (422)")
        envelope_hash = sha256_hex(canonical_json(packet.model_dump()))
        ts = int(packet.header.get("timestamp", 0))
        self.replay_guard.check(envelope_hash, ts, self.max_drift_ms)
        sender_id = packet.header.get("from", "")
        sender_pub_hex = self.passport_resolver(sender_id)
        if not sender_pub_hex:
            raise EnvelopeTamperError(f"Unregistered or unverified AgentPassport: {sender_id} (422)")
        envelope = SealedEnvelope(header=packet.header, ciphertext=packet.ciphertext,
                                  payload_hash=packet.payload_hash,
                                  signature=packet.signature)
        payload = envelope.verify(
            sender_public_key_hex=sender_pub_hex,
            recipient_private_key_hex=self.recipient_private_key_hex,
            harmonic_constant=self.harmonic_constant)
        try:
            self.manifest.validate_action(payload.action, payload.parameters)
        except ManifestValidationError as exc:
            raise EnvelopeTamperError(str(exc)) from exc
        self.replay_guard.record(envelope_hash)
        return payload


def attach_tamper_exception_handler(app: FastAPI) -> None:
    @app.exception_handler(EnvelopeTamperError)
    async def _tamper_handler(_: Request, exc: EnvelopeTamperError) -> JSONResponse:
        return JSONResponse(status_code=422,
                            content={"status": "REJECTED", "code": 422, "detail": str(exc)})
