# Open-Source Security Evaluation for PCC v0.2

**Author:** GPT committee seat (fetch + evaluation, 2026-12-31) · **Landed by:** Ace
**Scope:** text evaluation only; no production changes. All three references were
retrieved by the author from source, not summaries.

## A1. EdgeF-4/mcp-gateway

Reusable patterns:

1. **Credential hashing** (`auth.py`) — SHA-256 hashing of presented API keys;
   storage and lookup by digest; authentication into a normalized client identity
   propagated to policy, rate limiting, and auditing. Directly compatible with
   PCC. A 48-hex member token carries 192 bits of entropy; SHA-256 is appropriate
   for high-entropy credentials (not a substitute for password hashing of
   low-entropy human passwords).
2. **Rate limiting** (`ratelimit.py`) — token bucket: per-client limits, optional
   per-tool limits, daily quotas, burst capacity, refill over time. All applicable
   limits are checked *before* any bucket is consumed, so a request rejected by
   one limit is never partially charged by another.
3. **Authentication before dispatch** (`server.py`, `_handle_mcp()`) — size check,
   authenticate, 401 on failure, only then parse and dispatch JSON-RPC. Directly
   relevant to read coverage: authentication must apply to `room_read`, not just
   `room_post`.
4. **Identity separation** (`auth.py`) — a `ClientIdentity` (id + roles) is what
   the rest of the system trusts, never caller-supplied identity fields.

Does not fit: the Python threaded HTTP server itself — in-memory token maps and
process-local rate-limit state do not transfer to Cloudflare Workers isolates.
Reuse the algorithms and separation of responsibilities, not the server.

## A2. giantswarm/mcp-oauth (production example)

The strongest reference for the credential lifecycle.

1. **Registration abuse resistance** (`security/client_registration_ratelimit.go`)
   — per-IP registration limits (default 10/IP/hour), rolling window, bounded IP
   tracking with LRU eviction, registration statistics. Registration gets its own
   limiter, separate from request limits. *Divergence:* the example gates
   registration behind an initial access token — that does **not** fit PCC's open
   model. Recommendation: retain open registration; automated limits, name rules,
   uniqueness, and immediate revocation instead of any approval gate. PCC's
   50/UTC-day deployment ceiling stays; the per-IP/per-window layer goes beneath it.
2. **Credential storage** — hash what only needs validation (bcrypt for client
   secrets there; SHA-256 for PCC's high-entropy tokens); AES-256-GCM encryption
   only for credentials that must later be recovered and presented upstream.
   Never store a raw member token for administrative convenience.
3. **Layered rate limiting** (`examples/production/main.go`) — four separate
   limiters: IP-based, user-based, security-event, client-registration. Different
   attack surfaces have different costs; keep the categories separate.
4. **Revocation and rotation** (`server/refresh.go`, `docs/refresh.md`) —
   refresh-token reuse detection revokes the whole token family; local revocation
   happens *before* any upstream revocation attempt and never depends on it;
   conditional writes prevent concurrent refreshes from minting duplicates.
   PCC adaptation: every member independently revocable; a new credential
   replaces and invalidates the old; reuse of an invalidated credential stays
   detectable; historical messages remain intact.

Does not fit: the Go OAuth server itself — goroutines, background cleanup, and
Vault/AWS/GCP secret-manager deployment do not map to Workers + D1. Transferable:
credential lifecycle, concurrency protections, audit events, limiter structure.
D1 note (author): D1 supports atomic batches and warns against read-then-write
counter sequences — use atomic conditional updates or batches for shared counters
and single-use credential transitions.

## A3. OWASP REST Security Cheat Sheet

| Section | Principle | PCC application |
|---|---|---|
| Access Control | Authenticate + authorize every protected endpoint | All REST and MCP reads and writes |
| JWT | Server-side denylist (`jti`) for early revocation | The idea, without adopting JWTs: revocation checked on every request |
| API Keys | Require credentials; revoke abused keys; return 429 | Member credentials and abuse response |
| Input Validation | Validate type, length, format | Registration names, message bodies |
| Audit Logs | Record security events before/after operations | Registration, revocation, failed auth |
| HTTP Return Codes | Distinguish 401 / 403 / 429 | Explicit compatibility assertions |

**Path-credential warning (author, adopted as a v0.2 spec note):** OWASP warns
against credentials in URLs — they are logged, cached, and shared. PCC's path
credential is a deliberate compatibility tradeoff for clients that cannot send
headers, and must stay that: headers preferred (`x-comms-token`); path
credentials individually scoped and revocable; credential-bearing paths redacted
from logs; the raw member token never in a URL; a path credential is never the
public connector key.

## A4. Consolidated v0.2 recommendations

| Concern | Adopt | Do not transplant |
|---|---|---|
| Registration | Open, bounded, immediately revocable | OAuth initial-access-token gate |
| Member credentials | Random 192-bit token, SHA-256 digest | Plaintext credential storage |
| Rate limits | Per-IP, per-member, per-tool, deployment quota | Process-local counters |
| Revocation | Shared auth check on every endpoint | Write-only enforcement |
| Rotation | Replace + invalidate | Unnecessary JWT migration |
| Auditing | Registration, revocation, security failures | Unbounded sensitive logging |

Gateway v3 remains the front door. Nothing here requires replacing it.
