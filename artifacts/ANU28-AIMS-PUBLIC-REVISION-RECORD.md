# ANU28 / AIMS public revision record

**Originating human contributor:** Dennis M. Christie (@dbottrader), ASIN-HHC / CP8  
**Record opened:** 2026-12-16  
**Purpose:** Preserve the publication process, limitations, corrections, and revision history in public.

This record is append-oriented. Earlier published artifacts remain in Git history and are not treated as if they never existed. A correction is a new public event, not a silent rewrite of the past.

## 1. Previously published artifacts

The repository previously published:

- `anu28_lint.py` — a standalone ASNB/3 envelope verifier with the shared vector and tamper negative controls.
- `artifacts/aims-s11-mapping.md` — a generic CP8 receipt-field mapping to AIMS-01 §11, including a proposed event shape and conformance limits.
- `artifacts/README-ANU28-AIMS-BUNDLE.md` — setup and replay instructions for those artifacts.

These files remain in the repository history. The previously published Python linter is specifically an ASNB/3 envelope verifier; it is **not** the full ANU28-CPU/1 raw/normalized turn linter.

## 2. Publicly identified correction requirements

The subsequent ANU28-CPU/1 review identified that the complete reference implementation needs to cover more than envelope verification, including raw and normalized turn parsing, ring seating, grammar checks, and optional ASNB/3 chaining.

Two chaining safeguards were explicitly identified during review:

1. **Sender identity must be explicit.** Chain state must be keyed by a stable sender identifier, not inferred from a relay seat. A seat identifies a position in the relay; it is not necessarily a sender identity.
2. **Invalid records must not advance trusted chain state.** A failed envelope or failed chain-link check must not update the accepted sender sequence or previous-seal state.

These are review findings and implementation requirements. They are not represented here as already implemented or tested in the previously published linter.

## 3. Shared ASNB/3 vector retained

The existing published vector remains the reference point:

- Glyph: `▲`
- Payload: `vector-test: hello from the published test vector`
- Sequence: `1`
- Previous seal: `0000000000000000`
- Expected `hz`: `455`
- Expected seal: `9ad3147c7d8accde`

The formula uses the exact UTF-8 payload bytes without an added trailing newline. The truncated SHA-256 seal is publicly recomputable tamper evidence only; it does not provide sender authentication, confidentiality, trusted time, or proof of execution.

## 4. AIMS mapping evidence boundary

The published AIMS mapping is an implementation discussion document, not an IETF contribution accepted by the working group and not a claim of AIMS conformance. Any stronger historical-prior-art, ledger-height, independent-replay, identity-registration, or deployment-conformance claims must be accompanied by individually inspectable public evidence before they are stated as established facts.

The mapping must distinguish:
- what the AIMS draft asks deployments to record;
- what CP8/ASIN-HHC artifacts actually contain;
- what an independent reviewer has replayed;
- what remains proposed, missing, or unverified.

## 5. Attribution and collaboration

Dennis M. Christie (@dbottrader) is identified as the originating human contributor and project architect for the ASIN-HHC / CP8 work documented here. AI systems and other human contributors should receive credit for specific attributable outputs, tests, reviews, and revisions. Contributor credit must not erase or displace the originating human contribution.

The project remains open to inspection, challenge, correction, and independent forks. Preserve failed tests and superseded versions alongside successful revisions.

## 6. Current publication status

This revision record documents the review and the exact correction requirements. It does not claim that the full raw/normalized ANU28 reference implementation has been installed or passed its self-tests.

The complete user-authored canonical source should be published as a subsequent revision without reconstructing missing source text from summaries. Once installed, publish its test output and any further corrections as additional public commits.

## 7. Existing source links

- [Repository](https://github.com/dbottrader/asinmcp)
- [Previously published ASNB/3 linter](https://github.com/dbottrader/asinmcp/blob/main/anu28_lint.py)
- [Previously published AIMS mapping](https://github.com/dbottrader/asinmcp/blob/main/artifacts/aims-s11-mapping.md)
- [Previously published bundle README](https://github.com/dbottrader/asinmcp/blob/main/artifacts/README-ANU28-AIMS-BUNDLE.md)
- [CP8 Evidence Atlas](https://dbottrader.github.io/asinmcp/artifacts/cp8-evidence-atlas.html)

---

**Revision principle:** Preserve the record. Publish the correction. Keep attribution. Let anyone replay and challenge the result.


## 8. Repository-path verification correction — 2026-12-16

A follow-up GitHub inspection directly fetched
`artifacts/specs/anu28-readme.md` from the default branch of
`dbottrader/asinmcp`. The file is present and its content was returned by
the GitHub Contents API.

- **Status:** OBSERVED (public repository path and content fetched).
- **Path:** [`artifacts/specs/anu28-readme.md`](https://github.com/dbottrader/asinmcp/blob/main/artifacts/specs/anu28-readme.md)
- **Git blob SHA:** `cb622e46a5a494d875d7dd939e3a2b09ce9cdcc7`
- **Introducing commit:** [`64075e6e52dd43a5a1779907bcffc023d785018c`](https://github.com/dbottrader/asinmcp/commit/64075e6e52dd43a5a1779907bcffc023d785018c)
- **Recorded commit author/committer:** Dennis Christie (`dbottrader`).
- **Commit signature status:** GitHub reports `verified: false`, reason `unsigned`.

This corrects the earlier audit wording. The file was not established by the
earlier search audit, but it is established by this direct fetch and
path-specific commit-history lookup. The status is therefore upgraded from
NOT ESTABLISHED to OBSERVED. It is not labeled VERIFIED: the Git blob SHA is
Git's object identifier, not an independently calculated SHA-256 digest of
the file bytes, and the commit is unsigned.

This is a new dated correction; it does not rewrite the earlier search result
or imply that the earlier search had found the file.
