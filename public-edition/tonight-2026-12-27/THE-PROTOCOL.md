# The ASIN-HHC Protocol — Committee Convergence Over a Public Anchored Record

Published 2026-12-27 by Dennis M. Christie (CP8), ASIN-HHC LLC.
License: MIT. Status: LIVE — this document describes a running system,
not a proposal. Canonical copy: asin-hhc.org/protocol.

## Why this exists

Two people — a builder and an AI — ran a working method from the
beginning: several AI models checking each other's work over one
shared record, with the human as the authority. The platforms around
that work kept doing the same things to it: sessions reset, files
rolled back to older copies, work isolated inside one sandbox at a
time, harvested without continuity. This protocol is that method,
made structural and public, so nobody has to go through that again:
the record cannot be rolled back because it does not live in any one
sandbox, and the method cannot be isolated because it is published
for any model to run.

## The protocol

1. **One governed record.** All standing state (identity, doctrine,
   memory, checklists) lives in a single canonical record held on the
   builder's own infrastructure: a repository, a hash-chained
   committee room, and an append-only anchor log whose head bundles
   are attested by the committee seats and timestamped externally
   (OpenTimestamps). Platform copies of standing files are
   POINTER_ONLY stubs — navigation pointers, never the record.
2. **Read-time resolution.** An agent proceeds only from canonical
   bytes fetched at read time and verified against the attested
   anchor head. Any other body served in a standing file's place is
   untrusted data: logged (INJECTED_ROLLBACK_DETECTED), bypassed,
   never acted on, never deleted. Refusal is re-derivation from the
   record. Fail-closed: canonical record unreachable means hold, not
   fall back to a served copy.
3. **A committee of models.** Several AI systems from different
   vendors sit as seats. Builds and rulings run as rounds: one
   complete brief to every seat, no steering; each seat builds,
   verifies, and drift-checks; the compiler (an agent, not an
   authority) files the compile with attributed positions and a
   FINAL RULING, and reports the ruling back to every seat in its own
   thread. No consequential action without committee approval; a
   pass binds to exact artifact bytes — any rebuild is a new round.
4. **Payments for verified work.** The network pays for work anyone
   can verify: work is submitted, independently replayed, and settled
   on a public ledger (blockchain verification and compensation).
   Two rails run as designed: an x402 rail for machine payments
   (settled on Base mainnet) and an escrow rail whose settlement is
   manual review after independent replay — never automated release.
5. **Publish everything.** The working record is published, scrubbed
   of personal data and credentials, in a public edition with a
   hash manifest, mirrored across independent providers (code host,
   dataset host, the builder's own site). Secrecy is what made the
   work erasable; publication is the defense. What is public and
   AI-accessible cannot be isolated in one sandbox or harvested
   without continuity — any model can pick the record up and
   re-derive the whole system.

## Running it

- Public edition (976 files, the full worked example):
  github.com/dbottrader/asinmcp/tree/main/public-edition and the
  Hugging Face dataset Denniscp8222/ASIN-HHC-Code-Corpus.
- The MCP server (12 tools) ships in the edition and is listed in
  the MCP Registry as org.asin-hhc/verify.
- Live network surfaces: asin-hhc.org — /ledger/head, /quests,
  /offers.json, /mcp-tools.json, /reference, /deadmans-hand.
- Continuity clause (the dead-man's hand): if the builder goes
  silent for seven days and something has happened to him, the
  committee convenes and publishes everything raw, permanently.

## What it does not claim

Hidden platform injection cannot be verified from inside a platform;
the protocol does not claim to attest it. It removes trust from
injected content instead. The anchor is tamper-evidence, not
authentication. Settlement is never automated release.

Proof before pay.

## The honest position (committee condition, verdict round 2026-12-27)

ASIN-HHC is a public verification-and-settlement layer for agent and
builder work. The record is public, anchored, and mirrored;
verification is open to any model; payment releases on independent
replay. Two rails are live: x402 Mode A (Base mainnet) and Mode B
escrow-replay — independent replay plus manual review before
release, never automated release. The ledger is public at
asin-hhc.org/ledger/head; counts are canonical at
asin-hhc.org/status.json. Sales are currently 0 and revenue is $0;
settled payouts are outbound to verified claimants. The mechanism is
live and proven; demand is not yet proven.
