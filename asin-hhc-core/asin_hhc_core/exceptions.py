class AsinHhcError(Exception):
    """Base exception for ASIN-HHC Comms SDK."""


class ManifestValidationError(AsinHhcError):
    """Envelope/payload violates hhc-manifest.json rules."""


class EnvelopeTamperError(AsinHhcError):
    """Mid-transit alteration, signature/AEAD failure, drift, or replay (HTTP 422)."""

    status_code: int = 422

    def __init__(self, message: str = "Envelope integrity check failed (422)"):
        super().__init__(message)
