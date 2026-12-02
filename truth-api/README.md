# Truth API

Receipt Reader as a service: deterministic claim checks against the live
ASIN-HHC public record. No model issues a verdict — the caller supplies
extracted claims, and plain code disposes against the record
(provenance-index.json + proof-board.json, fetched at request time,
cached 60 s). Same input + same record = same verdict, every time.

**Live:** https://asin-hhc.org/truth
**Status:** v1.0, published 2026-12-02.

## Endpoints

### `GET /truth/health` — public

Returns the record the API is currently checking against:

```json
{
  "ok": true,
  "service": "truth-api",
  "version": "1.0",
  "record": {
    "head_hash": "fadbd275bc9885b12aa649af98e77d17a033aba6a22dc5dc12e6d8bc74fd85f6",
    "entry_count": 78,
    "board_updated": "2026-12-01"
  }
}
```

### `POST /truth/verify` — requires `x-api-key` header

Send extracted claims:

```json
{ "claims": [ { "text": "Quest 001 is CLOSED", "metric": "quest001_status", "value": "CLOSED" } ] }
```

or free text (checked sentence by sentence; weaker — no metric anchor):

```json
{ "text": "Quest 001 is CLOSED. The ledger holds 10,000 entries." }
```

Verdicts are `MATCH`, `NO MATCH`, or `NOT IN THE RECORD`, each with a
citation into the record.

#### Template vertical: agent-payment

Finance claims are checked against Proof Board escrows, never prose:

```json
{ "claims": [ { "template": "agent-payment", "escrow_id": "esc_254e4f162e33", "asserted_hhc": 12.5 } ] }
```

An escrow missing from the published board returns `NOT IN THE RECORD`
(the board may simply lag the ledger), never a guess.

## Receipts

Every `/verify` response carries a receipt:

- `receipt_id` — `trc_` + first 16 hex of SHA-256 over the canonical
  receipt body (service, version, record head, entry count, board date,
  timestamp, verdicts).
- `verdicts_sha256` — SHA-256 of the verdicts JSON.
- `record_head`, `record_entries`, `board_updated` — the exact record
  state the verdicts were computed against.

A third party re-runs the same claims against the same record head and
compares hashes. Receipts are hash-based in v1; fleet-key Ed25519
sealing (seq + epoch in the signed preimage, per handoff protocol v2)
is the documented next step — see `BUILD-NOTES.md`.

## Auth and limits

- `POST /verify` requires an `x-api-key` header; missing or wrong key
  returns `401`. The key is a Cloudflare Worker secret
  (`TRUTH_API_KEY`); ask Dennis for access.
- Rate limits (per IP, fixed 1-minute window, in-memory): 30 requests
  per minute on `/verify`, 60 per minute on `/health`. Over the limit
  returns `429` with `retry_after_seconds`.
- Request body cap: 1 MB.

## Files

- `worker.js` — the deployed single-module Worker (checker inlined
  verbatim from `ember-receipt-reader/checker.js`, the logic verified
  in the Cerebral Valley Ember submission). Deployed standalone as the
  Cloudflare Worker `truth-api` and inlined into `asinmolt-proxy`
  v3.8, which serves the `asin-hhc.org/truth*` paths (the API token
  used for deploys cannot create zone routes, so the site's existing
  worker carries the route — same code, same responses).
- `server.js` — the original stdlib-only Node prototype (no auth, no
  rate limit; local use only).
- `BUILD-NOTES.md` — design notes, live-test results, honest limits,
  and the status of the other market-memo directions.

## The record

- Provenance index: https://dbottrader.github.io/asinmcp/artifacts/specs/provenance-index.json
- Proof Board: https://dbottrader.github.io/asinmcp/artifacts/proof-board.json
- Identity anchor (ERC-8004 agent 1232993): https://asin-hhc.org/.well-known/agent-registration.json
