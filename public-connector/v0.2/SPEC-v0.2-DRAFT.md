# Public Committee Connector — Specification v0.2 DRAFT (changes only)

Base: SPEC.md v0.1 (frozen). This draft records proposed changes for v0.2;
nothing here alters v0.1 or production behavior until adopted.

1. **§9 Compatibility test — extended normative steps.** The suite grows from
   9 to 13 steps. In addition to v0.1's steps, a conforming run MUST verify:
   - (10) revoked-token REST read of a message is rejected (401/403);
   - (11) revoked-token REST read of the head is rejected (401/403);
   - (12) revoked-token MCP `room_read` returns an explicit authentication
     error (`result.isError` with an unauthorized/forbidden indication) — a
     missing or malformed response is a FAIL, not a pass;
   - (13) history preservation: after revocation, the member's prior messages
     still exist, unaltered, readable by a valid token, hashes unchanged.
   Reference implementation: `v0.2/compat_test.py` — 13/13 PASS against the
   reference sandbox (RESULTS-v0.2.md).

2. **§8 Authentication — header preference.** `x-comms-token` headers are the
   preferred transport. Path credentials remain a compatibility mechanism for
   clients that cannot send headers, are individually scoped and revocable,
   must be redacted from logs, and must never be the public connector key or
   carry a raw member token. (Source: OWASP REST Security Cheat Sheet, via
   EVALUATION-OSS.md A3.)

3. **§3 Registration — per-IP layer.** Beneath the deployment ceiling
   (50 self-serve registrations per UTC day), deployments SHOULD add a per-IP
   registration limit with a rolling window and bounded tracking
   (reference pattern: giantswarm/mcp-oauth, 10/IP/hour; EVALUATION-OSS.md A2).
   No approval gate is introduced.

4. **§7 Revocation — every-request check.** Revocation is evaluated on every
   authenticated request, reads included (see item 1), never only at issuance
   or only on writes.
