# CP8 receipt mapping to AIMS-01 §11

**Author / originating project architect:** Dennis Christie (@dbottrader)  
**Project:** ASIN-HHC / CP8  
**Mapping ID:** `cp8-receipt-aims11-v1`  
**Target:** IETF Internet-Draft `draft-ietf-wimse-aims-01`, §11, “Agent Monitoring, Observability and Remediation”  
**Status:** Implementation mapping and discussion input; not an IETF standard, conformance claim, or request to add a new wire protocol.

## 1. Purpose and scope

This note maps the existing CP8 / ASIN-HHC receipt and provenance approach to the audit-event requirements in AIMS-01 §11. The draft requires deployments to retain durable, tamper-evident audit records for authorization decisions and remediations, and lists seven minimum audit-event attributes. It also discusses change notifications, prompt remediation after revocation or risk signals, cross-system correlation, stable identifiers, and reconstruction of an agent task chain.

The proposal here is deliberately narrow: use a structured CP8 receipt as an evidence record that can be correlated with the deployment's identity, authorization, eventing, and enforcement systems. A receipt is not itself an identity credential, authorization decision engine, revocation channel, retention system, or proof that an action occurred.

## 2. §11 requirement-to-record mapping

| AIMS-01 §11 audit attribute | CP8 receipt field / evidence | Notes and limits |
|---|---|---|
| Authenticated agent identifier | `agent_id` plus identity-provider subject / WIMSE identifier | Keep the stable workload identifier distinct from a local short ID or public-key fingerprint. Bind the authenticated identity to the event through the deployment's authentication evidence. |
| Delegated subject, when present | `delegation.subject`, `delegation.issuer`, `delegation.scope`, `delegation.credential_ref` | Record the user or system on whose behalf the agent acted. Do not put bearer tokens, private keys, or raw credentials in the receipt. |
| Resource or tool accessed | `resource.type`, `resource.id`, `tool.name`, `tool.version` | Identify the actual target and, where useful, the service boundary. |
| Action requested and authorization decision | `action`, `authorization.decision`, `authorization.policy_ref`, `authorization.reason_code` | Record the request and the decision separately from execution outcome. A successful receipt write is not proof the requested action succeeded. |
| Timestamp and transaction/request correlation | `timestamp`, `event_id`, `trace_id`, `span_id`, `sequence`, `prev_hash` | Use an explicit timestamp format and a correlation identifier shared across relevant services. A hash-chain link can help order records but does not replace distributed tracing or trusted time. |
| Posture assessment or risk state | `posture.state`, `posture.source`, `posture.assessed_at`, `risk.level`, `risk.signals` | Record the assessment and its source/version. Do not imply the receipt independently validates the posture assertion. |
| Remediation/revocation event and cause | `remediation.type`, `remediation.cause`, `remediation.signal_ref`, `remediation.enforced_at`, `remediation.result` | Record receipt of the signal and the enforcement result. A receipt alone does not attenuate access or invalidate cached tokens. |

## 3. Suggested event shape

The following is a proposed application-level schema, not a new protocol requirement. Fields are illustrative; deployments should define required/optional status, privacy controls, retention, and canonical serialization.

```json
{
  "schema": "cp8-receipt-aims11-v1",
  "event_id": "urn:uuid:...",
  "timestamp": "2026-12-16T23:00:00Z",
  "agent": {
    "wimse_id": "spiffe://example.org/agents/worker-17",
    "local_agent_id": "deployment-local-id",
    "authenticated_identity_ref": "identity-event-or-credential-reference"
  },
  "delegation": {
    "subject": "user-or-system-reference",
    "issuer": "delegation-issuer",
    "scope": ["resource:read"],
    "credential_ref": "non-secret-reference"
  },
  "resource": {
    "type": "tool",
    "id": "tool-or-resource-identifier",
    "version": "version-if-known"
  },
  "action": {
    "requested": "read",
    "authorization": {
      "decision": "allow",
      "policy_ref": "policy-id-and-version",
      "reason_code": "policy-match"
    },
    "execution": {
      "status": "succeeded",
      "result_ref": "content-addressed-result-reference"
    }
  },
  "correlation": {
    "trace_id": "distributed-trace-id",
    "span_id": "operation-span-id",
    "sequence": 42,
    "prev_hash": "previous-event-digest"
  },
  "posture": {
    "state": "assessed-state",
    "source": "posture-provider",
    "assessed_at": "2026-12-16T22:59:59Z",
    "risk_level": "low",
    "signal_refs": []
  },
  "remediation": {
    "type": "none",
    "cause": null,
    "signal_ref": null,
    "enforced_at": null,
    "result": null
  },
  "evidence": {
    "receipt_digest": "digest-of-canonical-record",
    "signature_ref": "signature-or-attestation-reference",
    "retention_class": "deployment-policy-reference"
  }
}
```

## 4. Relation to existing ASNB/3 and CP8 components

- **ASNB/3 envelope:** provides a deterministic payload-derived `hz` value and a truncated SHA-256 seal over `glyph + hz + seq + prev + payload`. This is publicly recomputable tamper evidence. It is not a signature, authentication, encryption, trusted timestamp, or durable-retention guarantee.
- **BIP-340 registration/signing rail:** the existing comms SDK documents a separate identity registration signature and bearer-token flow. That mechanism must not be conflated with the ASNB/3 seal; deployments must verify the actual signer/identity binding for each audit event.
- **CP8 provenance / replay:** content hashes, parent references, and replayable artifacts can support investigation and chain reconstruction when the underlying event data and canonicalization rules are retained.
- **Enforcement plane:** revocation, privilege attenuation, token/cache invalidation, and policy re-evaluation must be performed by the responsible authorization and resource systems. A log entry records the event; it does not perform remediation.

Published ASNB/3 vector, for independent implementation checks:

- Glyph: `▲`
- Payload: `vector-test: hello from the published test vector`
- Sequence: `1`
- Previous seal: `0000000000000000`
- Expected `hz`: `455`
- Expected seal: `9ad3147c7d8accde`

## 5. Operational sequence

1. Authenticate the agent and resolve its stable WIMSE identifier.
2. Resolve delegated subject and authorization context for the requested action.
3. Emit a durable event recording request, decision, resource, posture, timestamp, and correlation identifiers.
4. Execute or deny the action according to the authorization system; record the outcome as a distinct fact.
5. On a relevant SSF / CAEP / RISC / WISE or deployment signal, enforce the required authorization change without undue delay.
6. Emit a remediation event with signal reference, cause, enforcement time, and result.
7. Retain the records under the deployment's security policy and preserve links needed to reconstruct the execution chain.

## 6. Gaps and conformance boundary

The existing public CP8 / ASIN-HHC material does **not**, by itself, establish full AIMS-01 §11 conformance. In particular, the following require deployment-specific evidence:

- a stable WIMSE identifier bound to the authenticated agent for each event;
- verifiable delegated-subject and authorization-decision evidence;
- durable storage, access controls, retention policy, and recovery;
- tamper-evidence across the retained audit log, with signer identity and key lifecycle handled separately;
- receipt and processing of relevant change notifications;
- measured revocation/attenuation enforcement and cache/token invalidation behavior;
- cross-service correlation and end-to-end task reconstruction tests.

The proposal intentionally reuses existing identity, authorization, eventing, and telemetry standards rather than asserting that CP8 or ASNB/3 replaces them. Section 11's policy details remain deployment-specific; this mapping is offered as an implementation pattern for review and interoperability discussion.

## 7. Sources

- [AIMS-01 §11 — Datatracker HTML](https://datatracker.ietf.org/doc/html/draft-ietf-wimse-aims-01#section-11)
- [ASNB/3 shared vectors](https://github.com/dbottrader/asinmcp/blob/main/comms-sdk/js/vectors.json)
- [ASNB/3 JavaScript SDK protocol notes](https://github.com/dbottrader/asinmcp/blob/main/comms-sdk/js/README.md)
- [ASIN-HHC Python envelope implementation](https://github.com/dbottrader/asinmcp/blob/main/comms-sdk/python/src/asin_hhc_comms/envelope.py)
- [CP8 / ASIN-HHC Evidence Atlas](https://dbottrader.github.io/asinmcp/artifacts/cp8-evidence-atlas.html)

**Attribution:** This mapping and the `cp8-receipt-aims11-v1` schema proposal were assembled under Dennis Christie's direction as part of the ASIN-HHC / CP8 project. The cited Internet-Draft remains an IETF work in progress; this note is an independent implementation mapping, not an IETF endorsement.
