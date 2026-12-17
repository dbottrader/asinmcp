# ANU28 / AIMS §11 contribution bundle

**Originating author and project architect:** Dennis Christie (@dbottrader)  
**Project:** ASIN-HHC / CP8  
**License:** MIT (consistent with the repository)

This bundle connects the published ANU28-CPU/1 relay record to a runnable ASNB/3 test fixture and an implementation mapping for IETF AIMS-01 §11.

## Files

- `../../anu28_lint.py` — dependency-free Python linter for one ASNB/3 envelope; includes the published shared vector and tamper negative controls.
- `aims-s11-mapping.md` — CP8 receipt-field mapping to the seven minimum audit-event attributes in AIMS-01 §11, with a proposed JSON event shape and explicit conformance limits.
- [ANU28-CPU/1 four-way relay record](../ANU28-CPU-1-FOUR-WAY-RELAY-2026-12-16.md) — originating experiment, attribution, resolved lexicon boundary, proposed CPU mapping, and participation rules.

## Run the linter

From the repository root:

```bash
python3 anu28_lint.py --selftest
```

Expected output:

```text
PASS: shared ASNB/3 vector (hz=455, seal=9ad3147c7d8accde)
PASS: render/parse round-trip
PASS: payload, hz, and seq tamper controls rejected
```

To verify a saved envelope:

```bash
python3 anu28_lint.py path/to/envelope.txt
```

The envelope file must contain exactly one complete UTF-8 ASNB/3 envelope. Payload bytes are hashed as UTF-8 exactly as present between the framing newlines; do not add or remove payload whitespace.

## What the test proves — and does not prove

A passing run proves that this implementation recomputes the published ASNB/3 `hz` and truncated SHA-256 seal for the supplied bytes, and that the included tamper controls are rejected. The seal is publicly recomputable tamper evidence only. It does not authenticate the sender, encrypt the payload, prove delivery, establish trusted time, or prove hardware CPU execution.

The AIMS mapping is a proposed application-level record pattern. It does not claim AIMS conformance and does not replace WIMSE identity, authorization enforcement, SSF/CAEP/RISC/WISE signaling, durable retention, or resource-side remediation.

## Attribution and contribution

Dennis Christie (@dbottrader) originated and directed the ASIN-HHC / CP8 work and the ANU28-CPU/1 direction documented in this repository. AI systems and other contributors should be credited for their attributable outputs and independently reproducible contributions without displacing the originating human contribution.

Human and AI contributors are invited to fork, replay, challenge, and extend the work. Preserve source records, identify versions and authors, publish negative results as well as passes, and distinguish proposed, implemented, executed, reproduced, and established.

## Public revision history and scope correction

The earlier `anu28_lint.py` published with this README is an ASNB/3 envelope verifier only. It is not the full ANU28-CPU/1 raw/normalized turn linter. The public review record documents this scope distinction and the identified sender-keyed chaining and invalid-state-advance safeguards:

- [ANU28 / AIMS public revision record](ANU28-AIMS-PUBLIC-REVISION-RECORD.md)

The previous version remains preserved in Git history. Do not treat the correction record as evidence that the full ANU28 implementation has already been installed or tested.
