from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

import jsonschema

from .exceptions import ManifestValidationError
from .jcs import canonical_json

__all__ = ["HhcManifest", "canonical_json", "sha256_hex"]


def sha256_hex(raw: str | bytes) -> str:
    if isinstance(raw, str):
        raw = raw.encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class HhcManifest:
    raw: Dict[str, Any]
    manifest_hash: str

    @classmethod
    def load(cls, path: str | Path = "./hhc-manifest.json") -> "HhcManifest":
        p = Path(path)
        if not p.exists():
            raise ManifestValidationError(f"Manifest not found at {p}")
        raw = json.loads(p.read_text(encoding="utf-8"))
        for key in ("manifestVersion", "agent", "network", "determinism", "tools"):
            if key not in raw:
                raise ManifestValidationError(f"Missing required manifest section: {key}")
        return cls(raw=raw, manifest_hash=sha256_hex(canonical_json(raw)))

    def validate_action(self, action: str, parameters: Dict[str, Any]) -> None:
        """Full JSON-Schema validation of {action, parameters} against the
        tool's inputSchema — nested properties + additionalProperties:false
        enforced, not just top-level required keys."""
        tools = {t["name"]: t for t in self.raw.get("tools", [])}
        if action not in tools:
            raise ManifestValidationError(
                f"Action '{action}' is not declared in hhc-manifest.json tools[]")
        schema = tools[action].get("inputSchema", {})
        try:
            jsonschema.validate({"action": action, "parameters": parameters}, schema)
        except jsonschema.ValidationError as exc:
            raise ManifestValidationError(
                f"Action '{action}' schema violation: {exc.message}") from exc
