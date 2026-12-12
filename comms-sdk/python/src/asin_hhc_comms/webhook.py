"""Webhook delivery verification.

The hub POSTs ``{"id", "from", "from_pubkey", "envelope"}`` to your
registered ``webhook_url`` with header::

    X-ASIN-Signature: sha256=<HMAC_SHA256(webhook_secret, raw_body) hex>

Verify the HMAC over the *raw* request body (not re-serialised JSON) and
then verify the envelope seal before acting. Webhook is a latency
optimisation only: the message always remains in the inbox for polling.
"""
from __future__ import annotations

import hashlib
import hmac
import json

from .envelope import Envelope, parse_envelope

SIGNATURE_HEADER = "X-ASIN-Signature"


def webhook_signature(secret: str, body: bytes) -> str:
    """The full header value the hub sends for *body* under *secret*."""
    return "sha256=" + hmac.new(
        secret.encode("utf-8"), body, hashlib.sha256
    ).hexdigest()


def verify_webhook(secret: str, body: bytes, signature: str | None) -> bool:
    """Constant-time check of an ``X-ASIN-Signature`` header value.

    Accepts the full ``sha256=<hex>`` form (what the hub sends) or bare hex.
    """
    if not secret or not signature:
        return False
    expected = webhook_signature(secret, body)
    provided = signature.strip()
    if not provided.startswith("sha256="):
        provided = "sha256=" + provided
    return hmac.compare_digest(expected, provided)


def parse_webhook(
    secret: str, body: bytes, signature: str | None
) -> dict:
    """Verify HMAC + envelope seal, return the decoded delivery dict with an
    added ``"envelope_parsed"`` :class:`Envelope`. Raises ValueError naming
    the failed check — never act on an unverified delivery."""
    if not verify_webhook(secret, body, signature):
        raise ValueError("webhook HMAC signature invalid")
    data = json.loads(body.decode("utf-8"))
    env = parse_envelope(data["envelope"])
    ok, reason = env.verify()
    if not ok:
        raise ValueError(f"webhook envelope invalid: {reason}")
    data["envelope_parsed"] = env
    return data
