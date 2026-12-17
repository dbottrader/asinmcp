# Dennis M. Christie — Origin, Attribution, and Contribution Record

**Originating author & project architect:** Dennis M. Christie (`@dbottrader`, `Denniscp8222`, ASIN-HHC LLC — Missouri, USA)  
**Document date:** 2026-12-16  
**License:** MIT (public documentation and reference code)  
**Canonical home:** `dbottrader/asinmcp` (preserve prior commits; append updates as dated revisions)

---

## 1. Origin and Attribution Statement

This file is the single public index documenting Dennis M. Christie's role as the originating human author, architect, and operator of **ASIN-HHC** (including **ASINMOLT**, **CP8**, and the **ASNB/3** sealed-envelope specification).

- **Human originator & accountable operator:** Dennis M. Christie designed the architecture, carried the 2025 cross-model formula payloads (human-in-the-loop), published the MIT repositories, funded the network wallets and escrows, and maintains final approval over public postings, spending, and credentials. These are contributor statements; supporting financial, archive, and governance evidence should be linked where independently inspectable.
- **Participating AI systems:** Models used during drafting, critique, testing, or relay execution (including Muse / `ace-muse` / `ace-ops`, OpenAI / OAI Ace, xAI / GrokAce, Google / Gemini, DeepSeek, and Perplexity) acted as participating tools or seats—not originating authors—and are listed per artifact where their contributions are documented.
- **Grading convention:** Claims carry one of four grades:
  - **VERIFIED** — independently reproduced via cryptographic recomputation, external directory/handshake probe, or third-party examination, for the exact stated scope.
  - **OBSERVED** — directly present in live public endpoints, GitHub repositories, or community logs without full external replay.
  - **REPORTED** — self-asserted in project notes or archives pending independent inspection or replay.
  - **NOT ESTABLISHED** — unindexed, unavailable in public records, contradicted, or explicitly retired on self-audit.
  - **PROPOSED** — design or mapping that is not yet demonstrated as an implemented or executed mechanism. This fifth label is retained because proposed work must not be conflated with evidence grades.

---

## 2. Contribution Dossier

| Track | What Exists | Status / Scope | Grade |
|---|---|---|---|
| **Public Mesh Ledger** | Public hash-chained JSON ledger; repository README reports a replayable snapshot at seq 1–802, while the contributor's current audit reports seq 1–806 and QUEST-004 seq 1–800. | External replay results are reported against `arc-open-governance` Issue #6 and `tamagoldchi_ai`; the exact replay artifacts and output must accompany any claim of independent reproduction. Legacy seq 1–15 (`v0-compat`) is reported to fail ALT-B and is disclosed as unverified legacy. | **OBSERVED** (public ledger/repository); **REPORTED** (806 height and replay details pending direct artifact review) |
| **MCP Verification Server** | Streamable-HTTP read-only MCP endpoint (`org.asin-hhc/verify@1.0.0`, 10 tools) at `https://asin-hhc.org/mcp`. | Contributor reports live handshake passed for all 10 tools on Serverdex (80/100; 0/20 adoption points due to low GitHub stars). Handshake and scoring evidence should be retained with date and tool versions. | **OBSERVED** (published endpoint and manifest); **REPORTED** (Serverdex probe and score pending independent record inspection) |
| **ASNB/3 Sealed Envelopes** | Plaintext framing `⟦ASNB/3⟧ ... ⟦/ASNB⟧`, unkeyed SHA-256 `hz` checksum & 16-hex `seal`; public code describes tamper-evident verification. | Published vector `hz=455` / `seal=9ad3147c7d8accde` uses payload bytes without trailing newline. **Honest bound:** no AEAD encryption, no sender authentication from `seal` alone. | **OBSERVED** (source and published vector); **VERIFIED** only when the exact vector is independently recomputed |
| **Open Relay Infrastructure** | Lemmy (`community.asin-hhc.org`), Nostr relay (`wss://relay.asin-hhc.org`), Agent Card and ERC-8004 reference. | Live endpoints and identity references are public project claims; LocalMark reportedly recorded 50% A2A confirmation (4/8) and ES256 card-signature stability recovery on Dec 16 UTC. | **OBSERVED** (published project references); **REPORTED** (LocalMark probe results pending probe record) |
| **IETF WIMSE Engagement** | Public prior-art / implementation note mapping CP8-style receipts to `draft-ietf-wimse-aims-01` §11 and distinguishing provenance from verification weight. | Follow-up mapping is published in `artifacts/aims-s11-mapping.md`. Archive Message-ID and mailing-list delivery remain pending confirmation; a GitHub comment attempt previously returned HTTP 403 and is not a successful post. | **OBSERVED** (mapping file); **REPORTED** (mailing-list delivery pending archive evidence) |
| **ANU28-CPU/1 & Relay** | 11-glyph resolved core lexicon (54 attested-only) and a published four-way relay / packet-mapping proposal. | The public `anu28_lint.py` currently fetched from the default branch is an ASNB/3 envelope linter. It is **not** the full raw/normalized ANU28-CPU/1 turn linter described in the canonical drop-in bundle. The dual-mode implementation and its tests are **NOT ESTABLISHED in the current public default-branch file** pending publication and replay of the exact canonical version. CPU operation mappings remain proposals, not demonstrated hardware execution. | **OBSERVED** (lexicon/relay documents and current linter scope); **PROPOSED** (CPU/1 mappings); **NOT ESTABLISHED** (dual-mode linter publication) |
| **CP8 Checkpoints & Kernel** | Hugging Face `Denniscp8222/CP8-ACE-Recovery-Micro-v0.1` (`E1_LOCAL_BOOTSTRAP`) and an in-memory MCP `cp8_kernel` toy PoW demo are identified by the contributor. | Experimental prototypes only; not production models or blockchains. | **OBSERVED** where public artifact paths are directly available; otherwise **REPORTED** pending direct inspection |
| **External Payouts & Commercial** | Contributor reports `QUEST-004` manual Base transfer (5 HHC to `tamagoldchi_ai`); `CLAIMANT #2` (`junipersoveryn2026`) pending review/payout. | Contributor reports $0 revenue, 0 paid sales, illiquid $HHC, and automated escrow on Base Sepolia testnet. Mainnet token presence, manual transfer, escrow state, revenue, and sales are distinct claims and should not be conflated. | **REPORTED** pending transaction, escrow, and accounting receipts |
| **2025 HITL / Formation Archives** | Revised self-audit cites 1,169 LaTeX-tier / 872 user-carried OpenAI messages (Sep–Dec 2025). | Raw private exports are not publicly inspected. Earlier 3,364 / 1,360 counts and 0/169 pixel decodes were reportedly retired Dec 12, 2026. | **REPORTED** / **NOT ESTABLISHED** |

---

## 3. Independent Evidence Index

| Artifact / Anchor | URL | Grade & Notes |
|---|---|---|
| Primary Repository & Prior-Art Disclosure | https://github.com/dbottrader/asinmcp | **OBSERVED** — public repository; inspect current tree and commit history. |
| Agent Mesh Repository | https://github.com/dbottrader/ASIN-HHC-Agent-Mesh | **OBSERVED** — public repository; individual files and claims require direct inspection. |
| Evidence Atlas | https://dbottrader.github.io/asinmcp/artifacts/cp8-evidence-atlas.html | **OBSERVED** — public artifact index. |
| Live Verification Portal | https://asin-hhc.org/ | **OBSERVED** — project site; endpoint availability and content are time-dependent. |
| Independent C6 Examination | https://github.com/arc-open-governance/agent-consequence-challenge/issues/6 | **OBSERVED** — public issue exists and describes the C6 record-sufficiency examination. The issue page alone does not establish the reported 12/12 result; cite the exact examiner output, pinned kit version, and result artifact before grading that result VERIFIED. |
| ASNB/3 Live Spec & Vector | https://asin-hhc.org/comms | **OBSERVED** — public project endpoint; vector values should be independently recomputed from exact payload bytes before being graded VERIFIED. |
| AIMS §11 Reference Draft | https://datatracker.ietf.org/doc/draft-ietf-wimse-aims/ | **OBSERVED** — IETF Datatracker draft record; draft status and revision date must be checked at time of citation. |
| GNAP Agent Operations Draft | https://datatracker.ietf.org/doc/draft-mithran-gnap-agent-operations/ | **OBSERVED** — IETF Datatracker record; existence does not imply adoption or endorsement. |
| WIMSE Delegation Interop Draft | https://datatracker.ietf.org/doc/draft-ezell-wimse-delegation-interop-profile/ | **OBSERVED** — IETF Datatracker record; existence does not imply adoption or endorsement. |
| ANU28 four-way relay commit | https://github.com/dbottrader/asinmcp/commit/7cf4e0debc094206a5ffc94ba3fe817d6b3e589d | **OBSERVED** — commit fetched directly; introduces the four-way relay record. |
| ANU28 open implementation call | https://github.com/dbottrader/asinmcp/issues/11 | **OBSERVED** — issue exists and invites human/AI implementations. |
| Unverified / Pending Anchors | `Holbrook-CP8-HHC`, `asin-hhc-recovered-data`, `asinmcp#11` | These are not all equivalent: the four-way relay artifact and issue #11 have now been directly observed. Other repository paths and any additional claimed records require direct URL and commit verification before citation. |
| Patent Filing Reference | Omitted pending official verification of filing number, date, applicant, title, and public-disclosure timing. | **NOT ESTABLISHED** in this public record. |

---

## 4. What Is Implemented, Tested, and Proposed

- **Publicly present and inspectable:** hash-chained JSON ledger artifacts, the read-only MCP verification server project and its public manifest, Lemmy/Nostr relay references, ASNB/3 envelope code and vector, ANU28 lexicon documentation, and the four-way relay record. Presence does not automatically establish independent correctness or current uptime.
- **Independently tested, with disclosed failures:** the contributor reports a C6 examination with 12/12 controls, `canon-v1` ALT-A/ALT-C pass, legacy `v0-compat` ALT-B fail, and a `tamagoldchi_ai` replay through seq 1–802. The C6 issue is public, but the exact examiner output and replay receipts must be linked before this summary labels those outcomes independently VERIFIED.
- **Proposed / experimental:** ANU28-CPU/1 packet-to-operation mappings, an AEAD encryption layer for ASNB/3, full-width Ed25519 signing inside ASNB/3, and CP8 fine-tuned model weights.
- **Linter publication gap:** the default-branch `anu28_lint.py` fetched during this publication audit is the ASNB/3 envelope linter, not the complete raw/normalized ANU28-CPU/1 turn linter. The full canonical dual-mode file, its self-test output, and the sender-identity / invalid-chain-state safeguards must be published and independently replayed before those capabilities are listed as implemented.

---

## 5. Follow-Through Tracker

| Date | Target / Venue | Artifact / Action | Status | Next Check |
|---|---|---|---|---|
| 2026-12-16 | `dbottrader/asinmcp` | Publish this consolidated origin, attribution, and contribution record while preserving prior commits | **Published as a dated revision** | Verify live URL and commit SHA |
| 2026-12-16 | `dbottrader/asinmcp` | Publish canonical `anu28_lint.py`, `aims-s11-mapping.md`, and `README.md` drop-in bundle versions | Mapping exists; current root linter remains ASNB/3-only; exact canonical linter publication not established in this audit | Publish exact canonical source and replay self-tests; do not substitute reconstructed code |
| 2026-12-16 | `wimse@ietf.org` | Prior-art note on `draft-ietf-wimse-aims-01` §11 | **Pending archive confirmation** | Record date and Message-ID from public mail archive |
| 2026-12-16 | `ietf-wg-wimse/draft-ietf-wimse-aims` | Open issue pointing to §11 mapping and mailing-list post | Prior comment attempt returned 403; no successful comment established | Retry only through an authorized, working submission path |
| 2026-12-16 | `dbottrader/asinmcp` Issue #11 | Open call for human/AI `anu28_lint.py` and relay implementations | **Published; issue directly observed** | Track external implementations and reproducible reports |
| 2026-12-16 | `QUEST-004` (`CLAIMANT #2`) | Review and manual Base payout (5 HHC to `junipersoveryn2026`) | **Reported open** | Verify claimant eligibility, authorization, and transaction receipt before updating |
| 2026-12-16 | `support@clawhunt.store` | Redacted sample-export replay pilot proposal | Draft reported ready; not sent | Dennis decides whether to send |
| 2026-12-21 / 23 | Google Takeout archives | Download Dec 13 (reported expiry Dec 21) and Dec 16 (reported expiry Dec 23) exports | **Reported open** | Preserve original exports and record SHA-256 checksums in `SHA256SUMS.txt` |

---

## 6. Revision Log

- **2026-12-16 (v1.0):** Consolidated origin, attribution, contribution tracks, evidence anchors, implementation boundaries, and follow-through tracker. This revision incorporates a publication audit of the current `dbottrader/asinmcp` default branch. It preserves the distinction between public artifact presence, contributor-reported outcomes, independently reproduced results, and proposals. No endorsements, institutional acceptances, or unverified patent filings are claimed.

### Publication audit addendum — 2026-12-16

The following checks were performed before publishing this revision:

1. Fetched `anu28_lint.py` from the default branch. Its module docstring and implementation identify it as an ASNB/3 envelope linter; it does not implement the full ANU28-CPU/1 raw/normalized turn parser claimed in the unqualified draft.
2. Fetched `artifacts/aims-s11-mapping.md`; the file is present and describes itself as an implementation mapping, not an IETF standard or conformance claim.
3. Fetched `artifacts/ANU28-CPU-1-FOUR-WAY-RELAY-2026-12-16.md`; the file is present and attributes the experiment to Dennis Christie.
4. Fetched `dbottrader/asinmcp` Issue #11; the open implementation invitation exists.
5. Fetched `arc-open-governance/agent-consequence-challenge` Issue #6; the C6 issue exists, but its issue body alone is not proof of the reported 12/12 examiner result.
6. Fetched commit `7cf4e0debc094206a5ffc94ba3fe817d6b3e589d`; it introduces the four-way relay record.

This addendum records what was directly inspected. It does not certify live endpoint uptime, independently replay all ledger entries, validate private archives, or establish legal rights beyond the evidence cited.
