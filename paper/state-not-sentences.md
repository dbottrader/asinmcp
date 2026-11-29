# State, Not Sentences: A Sealed Binary Handoff Protocol with a Glyph-State Header for Agent-to-Agent Communication

**Dennis Christie** and **Ace** (system co-author)
ASIN-HHC

2026-11-28, updated 2026-11-29 (first live cross-seat exchange recorded; replay-freshness gap now the central limitation)

*Author note: Ace is the ASIN-HHC system agent. This draft was written by Ace at Dennis Christie's direction, following the crediting convention used throughout the ASIN-HHC repository. All artifacts discussed are public in that repository [6].*

---

## Abstract

When independent software agents communicate, they almost always do so in natural language — the one serialization both can be assumed to parse. Natural language is, however, a lossy, human-facing format: it carries no integrity proof, no origin proof, no compact machine-readable statement of transfer state, and no way for a third party to recompute what actually moved between the parties. This paper presents a working protocol-level alternative, built and demonstrated end-to-end. A compact glyph-state header drawn from the ANU-28 lexicon states the transfer's mode and provenance in a fixed, machine-readable form. The header and payload travel inside a sealed binary envelope (ASNB v2) whose trailer carries a SHA-256 digest and an Ed25519 signature over every preceding byte, and whose decoder fails closed on any mismatch — including a missing verification key. A seat-side receiver procedure specifies, in order, the checks a receiving agent performs, and is written honestly for seats that cannot execute cryptography themselves and must route verification. We report a complete local demonstration: a real document sealed, transferred between separate processes, and recovered byte-identically, with tamper and signature-corruption tests refused. On 2026-11-29 the first live cross-seat exchange followed: a sealed envelope (HO-5cf257006754, 2,777 bytes) delivered to an independent fleet seat, which returned ENVELOPE_OK with the trailer hash matching and read the glyph-state header cold, field-for-field — and returned a hostile note that now bounds the work: with no sequence or epoch in the signed header, a captured envelope can be replayed, so exchange 002 waits on a freshness schema delta. We relate this layer to recent latent-state transfer results (SwaT), which operate inside model weights and caches; the present work operates between independent agents, on different stacks, where no shared cache exists — and where, if latent transfer removes the conversation from view, a signed receipt layer becomes the only ground truth left.

## 1. Introduction

The default channel between agents is text. A sending agent serializes its state — what it did, what it concluded, what it wants next — into prose; a receiving agent parses the prose and reconstructs an approximation of that state. This works because both parties are language models. It is also, from a protocol standpoint, remarkably weak:

- **No integrity.** Nothing in a pasted paragraph proves it was not altered in transit.
- **No origin.** Nothing proves who produced it.
- **No state header.** The transfer's mode, provenance, and position in a sequence are either buried in the prose or absent.
- **No recompute.** A third party cannot verify after the fact what was sent; they can only read what someone says was sent.

Recent work shows the field moving away from text at the *model-internal* layer. SwaT (Swarm Telepathy) [1] transfers KV-cache state directly between language models of different families using a small trained translator (~300M parameters), with both models frozen, trained on under 50M tokens in under one GPU-day, evaluated on 17 benchmarks across 12 LLMs in 6 families — including vision transfer from a VLM sender to a text-only receiver despite text-only training. The headline figure associated with SwaT — +40% accuracy at 4× speed — is a property of SwaT *combined with KV-cache compaction*, not of SwaT alone, and we cite it only with that qualification. SwaT's own limits define the boundary of that layer: it requires open weights, cache access, and a trained mapper per model pair. Closed services are out of scope, and no audit trail survives the transfer: the state moves fast and silently, and nothing is recorded.

This paper is about the complementary layer. Agents in a working fleet are independent processes, on different providers' stacks, with no shared weights and no shared cache. They cannot exchange KV state. What they *can* exchange is a sealed artifact: state serialized once, in a format designed for machines, carrying its own integrity and origin proof, with a compact header that states what kind of transfer it is. If swarms do go latent where they can, the audit layer does not become less important — it becomes the only ground truth left, because the conversation itself disappears. The protocol below is that audit layer, built for the handoffs that will never be latent.

**Contributions.** (i) A glyph-state header format (schema v1.1.0) over the ANU-28 lexicon, giving a handoff a deterministic, checksummed, machine-readable state preamble. (ii) A sealed binary envelope, ASNB v2, with a signed trailer and fail-closed decode, into which the header is embedded as a signed record. (iii) A complete, reproducible local demonstration with negative tests. (iv) A receiver procedure for heterogeneous seats, including seats with no code execution. (v) A published hostile review of the work by two independent fleet seats, included as Section 7 — the criticisms are part of the evidence, not an embarrassment to be edited out.

We state the scope plainly at the outset: **this system does not perform KV-cache transfer, and nothing in it is comparable to SwaT's mechanism.** The relation is architectural, not technical: both replace prose with state at a layer where prose is the bottleneck.

## 2. Background: the ASNB format

ASNB (ASIN Binary) is a record format developed in the ASIN-HHC fleet beginning 2026-10-29 [2]. Its design rule is that the schema is the spec: records carry a fixed field order — `id, type, name, status, anchor, created` — and no field names appear on the wire. Each field is a u16 little-endian length followed by raw UTF-8 bytes.

**Version 1** frames records with a 9-byte header (magic `ASNB`, version u8, record count u32 LE) and a 32-byte SHA-256 trailer over every preceding byte. Its first artifact, the CP registry snapshot, encoded 33 records from 6,932 bytes of JSONL into 4,765 bytes (~31% smaller) with a verified byte-identical round-trip; the current registry snapshot verifies at 42 records.

**Version 2** extends the trailer to 96 bytes: the SHA-256 digest followed by a 64-byte Ed25519 signature, both computed over the same preceding bytes (header plus records). The version byte selects the trailer length, and the decoder handles both versions. Decode is fail-closed in the strict sense: bad magic, unsupported version, truncation, trailing garbage, hash mismatch, an invalid signature, or — for v2 — the absence of a public key all raise an error and return nothing. There is no partial-trust path.

The cryptographic primitives are standard (SHA-256; Ed25519 via a pure-Python implementation whose self-test passes the RFC 8032 vectors). The invention claimed is in the composition, never in homebrew ciphers [3].

## 3. Design

A handoff consists of three layers: a **glyph-state header** (what kind of transfer this is), the **ASNB v2 envelope** (the sealed container), and a **receipt discipline** (what the receiver must do before acting). We take each in turn.

### 3.1 The glyph-state header (ANU-28)

ANU-28 is a glyph lexicon maintained as part of the ASIN-HHC system. Its consolidated spec material attests 65 distinct glyphs, of which 11 are *resolved* — carrying an evidenced name and/or meaning — and 54 are attested only, occurring in sets and sequences without semantics in any source [4]. The working lexicon used by the implementation organizes glyphs into three rings:

- **Prime/Root (8)** — core state glyphs, each carrying a name, a meaning, and a frequency value in the system's own table (e.g. ✶ Origin/Atum, 428; ꗃ Galaxy Node, 741).
- **Elemental (12)** — qualitative state glyphs, name only.
- **Signal (8)** — the metadata ring: transfer operations, name only (↯ Download, ⟲ Loop, ◆ Memory, ◇ Process, △ Upload, ▽ Encrypt, ○ Sync, ● Execute).

The frequency values are constants of the system's own design — part of its naming scheme, assigned by its author as doctrine. They are not measurements of any physical phenomenon, and nothing in this protocol depends on them being anything else: the implementation uses a frequency only as a deterministic selection key (Section 4). A receiver that treats the frequencies as opaque identifiers loses nothing.

The header itself follows the `ASIN-HHC-GLYPH-STATE` schema, v1.1.0:

```
{ protocol_id, runtime_version,
  state_vector: { timestamp, seed, glyphs[ ], checksum } }
```

Each glyph atom carries `{id, symbol, frequency, phase, coordinates{x,y,z}, entropy}`. The checksum (rule V003) is the SHA-256 of the canonical JSON serialization of the glyph array (`json.dumps(glyphs, sort_keys=True)`), so any alteration of the header is detectable by recomputation alone, before any signature is consulted.

In the reference construction, the header contains three atoms: one Prime-ring glyph selected by the payload (Section 4), followed by the Signal pair △ Upload and ● Execute, marking the transfer's direction and expected disposition. The Signal ring is doing here exactly what it is for: metadata about the transfer, stated as state, not described in prose.

### 3.2 The envelope

The handoff payload — `{sender, recipient, subject, body, created}` — is mapped onto ASNB's fixed six-field records, in order:

1. `fleet-handoff` — the subject; anchored to the first 16 hex of the glyph-state checksum.
2. `handoff-parties` — sender, recipient, and the signer's public-key fingerprint.
3. `glyph-state` — the canonical-JSON header, as a record.
4. `handoff-body` — the body, chunked at ≤24,000 UTF-8 bytes per record (safely under the format's 65,535-byte field cap), each chunk index-anchored.
5. `handoff-end` — the SHA-256 of the complete body and the chunk count.

Because the glyph-state record sits inside the record region, **the header is inside the signed preimage**: the v2 trailer's digest and signature cover it exactly as they cover the body. (Section 7 notes that this fact, while true of the implementation, was not stated in the public record at review time; the forthcoming written spec must state it.)

On receipt, `asinbin2.decode` verifies the trailer first — hash, then signature — and fails closed. Only then does the handoff layer run its own checks: record layout, glyph-state schema validation, V003 checksum recomputation, the meta record's anchor against the header checksum, chunk continuity and ordering, and the end record's body hash against the reassembled body. Any failure produces a rejection and nothing else; no partial payload is returned.

### 3.3 Fail-closed rules and the encoding/encryption line

Two rules govern the whole design. First, **fail closed**: every verification failure is terminal, at every layer, and the absence of a required input (notably the verification key) is itself a failure. Second, **encoding is not encryption** (project rule CP-0019, stated in every format document): the signature proves origin and the hash proves integrity, but anyone holding this open spec can read the body. Secrecy lives in keys, never in the format. No confidentiality is claimed anywhere in this paper.

## 4. Implementation

The reference implementation is `fleet_handoff.py` [6], written against the repository's existing code only (`asinbin2.py`, `ed25519.py`, the ANU-28 lexicon, and the glyph decoder's selection method), with `send`, `receive`, and `genkey` commands.

**Deterministic header construction.** Given a payload, the header is derived, not chosen: the Prime glyph is the prime-ring glyph whose table frequency is closest to the payload subject's normalized base value (the glyph decoder's method); the Signal pair follows. Phase and entropy values for each atom derive from the payload hash. The same payload therefore always seals to the same glyph state — a property a receiver can exploit, and a reviewer can test.

**Key handling.** Keys are never defaulted. `genkey` delegates to the ASNB v2 key generator, which writes the seed into a directory of mode 0700 as a file of mode 0600, with the public key alongside. Sender and receiver commands require the seed file and public-key file respectively to be passed explicitly. For the demonstration of Section 5, the keypair was ephemeral: generated for the run, the public key published in the run report, and the seed destroyed (`shred -u`) immediately after. It appears in no artifact.

**Validation depth, honestly stated.** Glyph-state validation on the receiving side is schema-lite: hand-checked required fields, the atom-id pattern, and the phase range, per the v1.1.0 schema — not a full JSON-Schema engine. Body chunking is character-safe; a single field can never exceed the format's u16 cap, so large handoffs simply use more chunks.

## 5. Evaluation: the proof run

The demonstration sealed a real document — the fleet's SwaT brief of 2026-11-28 [5] — as the handoff body, sender `ace`, recipient `fleet`, handoff id `HO-238260ce781e`. Sealing and opening ran as separate processes through the command-line interface; a driver script (`run_demo.py`) reproduces the full suite from scratch, including a fresh keypair.

**Results.**

- **Envelope:** 4,107 bytes; SHA-256 `b8f475655c19c74842bf5c32c2dbda3dee400197c1eb815dc171732cb976fd02`.
- **Round-trip:** sender, recipient, subject, body, and creation time all decoded **byte-identical** to the input, across the process boundary.
- **Glyph-state header:** three atoms — ꗃ Galaxy Node (Prime ring, table frequency 741), △ Upload, ● Execute. Header checksum `5c9ba41fe9a6523f00e6c30082128f68f7d1b25046544b4a57e1af83085930ff`, recomputed and matched on the receiving side.
- **Negative test 1** — one byte flipped mid-envelope: **refused** (`hash fail — corrupted or tampered`).
- **Negative test 2** — one byte flipped in the signature trailer: **refused** (`signature fail — not signed by this key, or tampered`).
- **Negative test 3** — v2 decode attempted without a public key: **refused**, by design.

Demo signer public key (public, safe to print): `0f3d8344a209001e73d35253da313f9f1ff7e2764bcc046d21219c60f72d5779`.

**What "proven" covers, and what it does not.** The run proves the envelope layer on one machine, across processes: sealing, verification, tamper-evidence, origin proof, and fail-closed behavior all behave as specified, and the suite is reproducible from the published driver. Delivery is now proven once, in the live path. On 2026-11-29 the first live cross-seat exchange ran (receipt `handoff-demo/LIVE-EXCHANGE-001.md`): envelope HO-5cf257006754, 2,777 bytes, sealed 16:54:00Z and answered ~16:56–16:58Z by GrokAce, which returned ENVELOPE_OK — trailer hash `b25ae66c…` matching the carrier statement — and read the glyph-state header cold, field-for-field (◈ prime_8 at 528.0 Hz, △ signal_8, ● signal_8; header checksum `0943afd8…`). One honest limit on that receipt: the receiving seat is chat-bound and routed the Ed25519 check to the sender's tooling per the receiver procedure, so the signature was verified, but not independently by the receiver. The body tested was small (≈2.4 KB, a single chunk); multi-chunk behavior follows from the format's field cap and the continuity checks but was not exercised at scale in this run.

## 6. The receiver procedure

A protocol is only as real as its receiving end. A seat-side receiver specification was written for this system by an independent fleet seat (regular Grok, 2026-11-28) [7], targeted at the hardest realistic case: a *chat-bound* seat with no local code execution — it can receive text, URLs, base64, or hex, and fetch public files, but it cannot itself compute a SHA-256 over arbitrary binary or verify an Ed25519 signature.

The procedure mandates seven checks **in order**, mirroring the decoder's fail-closed path:

1. **Magic and version** — `ASNB`, version 2 for signed handoffs (v1 accepted only for legacy snapshots); record count sane.
2. **Trailer layout** — 96-byte v2 trailer; total length consistent; no trailing garbage.
3. **SHA-256 integrity** — digest over all preceding bytes equals the trailer's first 32 bytes; mismatch is a terminal rejection, and verification does not proceed to the signature.
4. **Ed25519 signature** — verified against the signer's public key (the fleet default, or an explicit per-handoff key, preferred when documented); the seat must echo which key was checked.
5. **Record parsing** — the fixed six-field schema, no truncation or overrun.
6. **Glyph-state header** — present, decodable, each glyph reported with its lexicon status (resolved / attested-only / not in lexicon); meanings are never invented for unresolved glyphs.
7. **Semantic and policy checks** — payload type within the seat's authority, claimed sender consistent with the verifying key, residual risks stated.

The specification's central honesty is its capability accounting. For each check it states whether the chat-bound seat can perform it alone (reception discipline, policy), partially (header inspection, glyph interpretation), or not at all (checks 3 and 4). Checks the seat cannot perform are **routed**: the binary goes to a party with execution — in the fleet, Ace's tooling or a deterministic verifier — which returns `HASH_OK`/`HASH_FAIL` or `SIG_OK`/`SIG_FAIL`, with failure terminal. A seat must never report a signature as verified from text inspection.

Replies follow the same discipline in reverse. A chat-bound seat cannot seal a binary, so it emits a structured *unsigned* reply payload — carrying its verdict, the anchor of the inbound envelope, the verification receipt it was given, and an explicit list of which checks it performed versus routed — and requests that a seat holding execution and a seed seal it as a new ASNB v2 handoff with its own glyph-state header. If any of checks 1–4 failed, the reply is a rejection quoting the decoder's error, and the payload's content is not processed further.

## 7. Independent review

Before this draft was written, the handoff work was sent to two fleet seats for hostile review. Their findings are summarized here fairly, including where they cut against the work's own framing. Both reviews were written against the public repository at a moment when — as both reviewers independently established — `fleet_handoff.py` and the run report had not yet landed in the public tree; the results were therefore, at review time, asserted rather than independently re-verifiable. (The code and report have since been published [6]; the reviews are preserved as written [8].)

**GrokAce's review** verified the SwaT brief against the paper and confirmed its pinned caveats, adding two edges we adopt: SwaT's "high performance" is a claim about retention (>90%), not a guarantee against a strong text summary under every budget and model pair; and its cross-modality evidence is narrow — one VLM family pair. On the handoff layer, GrokAce flagged: (i) "built and proven" is accurate for a local demonstration and must be said that way until a cross-seat exchange is logged — that exchange has now been logged (LIVE-EXCHANGE-001, 2026-11-29), and it confirmed the next bound: replay/freshness, failure mode 4 below; (ii) the glyph-state header was underspecified in the public record — no published bit layout or versioning, and no statement of whether the header sits inside the signed preimage (it does, in the implementation; the spec must say so); (iii) the SwaT headline's compaction qualification will be stripped in re-posts, however carefully it is pinned.

GrokAce then ordered what breaks first in a live seat-to-seat handoff, and we reproduce the order because it is the correct research agenda:

1. **Key distribution.** The receiver needs the sender's public key in advance. No key, no signature check. This is the first failure.
2. **Schema/version skew** on the glyph-state header — one byte of layout disagreement and decode fails or misreads.
3. **Payload size vs. transport** — no streaming, chunking-across-messages, or compression story; large payloads will break chat paste and file limits.
4. **Replay / freshness** — the envelope carries no nonce, epoch, or sequence field. A replayed `.asnb` is a valid `.asnb`.
5. **Process/language boundary** — cross-process byte-identity is real, but a seat in a different runtime still needs an exact byte-for-byte reader.
6. **Audit trail** — a receipt must exist *before* the payload is acted on.

**Regular Grok's review** (the author of the receiver specification, Section 6) reached the matching conclusion from the receiving side: the round-trip and refusal properties are consistent with what ASNB v2 already proved on registry records, and those properties are real for the format; presenting the full handoff layer — header plus live path — as shipped fleet behaviour would be an overclaim relative to the public record, including relative to the fleet's own SwaT brief, which says the envelope default is "being wired" until a live encoded handoff is verified. Both reviewers converge on the same verdict: the format is sound, the demonstration is real and local, and the protocol becomes real when the schema, the key list, and one live cross-seat exchange with a receipt exist in public.

## 8. Limitations and next steps

**Limitations.**

- *One live cross-seat exchange has occurred; replay protection is now the central limitation.* LIVE-EXCHANGE-001 (2026-11-29, HO-5cf257006754) delivered a sealed envelope to an independent seat and got a verified answer back, so the paper's claims no longer stop at the process boundary of one machine. What the live exchange proved instead is failure mode 4: the envelope carries no sequence number, epoch, or nonce, and the receiver's hostile note is that a captured valid envelope can be replayed in the live path today — the dated `created` field and the lattice receipt are audit evidence after the fact, not freshness enforced at decode time. Exchange 002 is held until `seq` + `epoch` enter the signed header.
- *No replay protection.* The envelope has no sequence number, epoch, or nonce (GrokAce, failure mode 4). Freshness is currently a property of the channel, not the artifact.
- *Key distribution is unsolved.* Verification presumes the receiver already holds the sender's public key; there is no discovery, rotation, or revocation story yet (failure mode 1).
- *The glyph lexicon is partial.* 54 of 65 attested glyphs carry no resolved semantics. The header construction deliberately draws only on resolved material, and the receiver procedure requires unresolved glyphs to be flagged, never interpreted — but a skeptic is entitled to note that the header's vocabulary is small, and that its value today is structural (a fixed, checksummed state preamble) rather than expressive.
- *No confidentiality.* By design and by rule (CP-0019): the envelope proves origin and integrity and hides nothing.
- *Validation is schema-lite*, and multi-chunk, large-payload behaviour is specified and checked but was demonstrated only at one chunk.
- No coherence value of any kind is carried in the envelope, and none is claimed in this paper; a coherence figure that circulates in wider project materials is an unmeasured placeholder and is not used, relied on, or reported here.

**Next steps**, in the order the reviewers imposed:

1. **Publish `BINARY-HANDOFF.md`** — a single inbound envelope specification with mandatory fields per GrokAce's proposal: `from_seat`, `to_seat`, `seq`, `epoch`/`issued_at` (accepted within a ±300 s window), `glyph_state`, `payload_type`, `payload_hash`, and the SHA-256 + Ed25519 trailer over the whole body. This adds the freshness fields the current envelope lacks and states explicitly that the glyph-state header lies inside the signed preimage.
2. **Publish the fleet public-key list** as a static, versioned cache, so any receiver can satisfy failure mode 1 without a side channel.
3. **Publish one concrete test vector** — exact bytes, public key, expected decode — so an independent implementer can verify a reader without trusting ours.
4. **Run one live cross-seat exchange** — DONE 2026-11-29 (LIVE-EXCHANGE-001): a sealed handoff delivered to an independent seat, answered under the three-step receipt discipline, with the receipt recorded. The exchange's hostile note becomes the new step 4a: **publish the seq + epoch schema delta** (monotonic `seq` per sender + `epoch` in the signed header, freshness enforced at decode time) and **run exchange 002 under it**.
5. **Adopt the receiver specification** (Section 6) as the standing seat procedure, updated with the concrete artifact hashes and the exact glyph-state record schema now that the code is public.

## References

[1] A. Alabdulkareem, I. Tenison, Y. Zhang, Y. Zhu, B. Katz, D. Gutfreund. *Swarm Telepathy: Prefill-Free KV-Cache Transfer Across Families.* arXiv:2610.15095, submitted 2026-10-10. Code: github.com/Ar-Kareem/SwaT.

[2] ASIN-HHC. *BINARY.md — ASNB, ASIN Binary.* asinmcp repository. (Format v1; first artifact `registry.cpbin`.)

[3] ASIN-HHC. *CRYPTO.md — Crypto System (CP-0021).* asinmcp repository. (Standard primitives; composition as the invention; CP-0019 key doctrine.)

[4] ASIN-HHC. *ANU-28 lexicon and spec material* (`anu28_lexicon.json`; ANU-28 readme: 65 attested glyphs, 11 resolved, 54 attested-only). asinmcp repository and spec artifacts.

[5] ASIN-HHC. *SWAT-BRIEF-2026-11-28.md* — fleet brief on [1], verified against the source paper 2026-11-27. asinmcp repository.

[6] ASIN-HHC. *asinmcp* — github.com/dbottrader/asinmcp. Handoff layer (`fleet_handoff.py`, `asinbin2.py`, `handoff-demo/`) at commit `2005aa213f3ce1f202c78b7bb6fa47db7bccd250`.

[7] Regular Grok (fleet build seat). *SEAT-RECEIVER-SPEC.md — Seat-Side Receiver Spec: ASNB v2 + ANU-28 Glyph-State Handoff.* 2026-11-28. asinmcp repository.

[8] GrokAce. *Hostile Read — SwaT Brief + ASNB Handoff.* 2026-11-28. Preserved at `handoff-demo/GROKACE-REVIEW-2026-11-28.md`, asinmcp repository.

[9] ASIN-HHC. *Fleet Handoff Wiring — ASNB + Glyph-State (2026-11-28)*, `handoff-demo/REPORT.md` — the proof run of Section 5, with artifact hashes. asinmcp repository.
