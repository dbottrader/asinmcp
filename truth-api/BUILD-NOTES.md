# Truth API — build notes (2026-12-01)

Order: Dennis, 2026-12-01 ~13:58 CST — "Let's build it then some exceed
expectations", on the six-direction market memo pasted the same hour.
Ace's mapping of the memo (in-window, before the order): #3 and #6 already
built, #5 exists in prototype, #2 and #4 partial, #1 wholly untouched.

## What was built in this pass (prototype, tested live)

`server.js` — stdlib-only Node, no keys, no spend, no disk state.
Reuses the shipped Ember-submission `checker.js` verbatim (same file the
Cerebral Valley submission verified), so verdicts are the same logic that
is already published. No model issues a verdict: the caller supplies
extracted claims (Ember extraction in production); the server disposes
deterministically against the live public record.

- `GET /health` — record head hash, entry count, board date.
- `POST /verify` — `{claims:[{text, metric?, value?}]}` or `{text}`.
  Returns verdicts plus a receipt: `receipt_id` = `trc_` + first 16 hex of
  SHA-256 of the canonical receipt body, `verdicts_sha256`, `record_head`,
  `record_entries`, `board_updated`, `checked_at`. A third party re-runs
  the same claims against the same record head and compares hashes.
- Vertical #1, first template — `agent-payment` (finance):
  `{template:"agent-payment", escrow_id, asserted_hhc}` checked against
  the Proof Board escrows in the live record, never against prose.

## Live test results (2026-12-01 ~14:40 CST, server on :8787, then stopped)

Record head `fadbd275…`, 78 entries, board updated 2026-11-19.

- Demo claims: MATCH (Quest 001 CLOSED) / NO MATCH (ledger 10,000 vs
  record 479) / NOT IN THE RECORD (guaranteed 5% return). Receipt
  `trc_8072d7d57416c9ed`.
- Payment vertical: `esc_1fa52cd08778` asserted 5.0 → MATCH, FUNDED;
  asserted 9.0 → NO MATCH (record 5.0); `esc_254e4f162e33` (QUEST-002
  Alpha, 12.5 HHC) → NOT IN THE RECORD.

## Honest finding: the Proof Board is stale

`proof-board.json` was last updated 2026-11-19. QUEST-002's escrows
(`esc_254e4f162e33`, `esc_0ff532a66f94`, funded 2026-11-30) are not in it
yet, so the finance vertical correctly refuses them today instead of
guessing. The vertical is only as trustworthy as the board's freshness.
Fix before this is shown to anyone outside: publish a refreshed
proof-board.json including QUEST-002, then re-run the payment test.
(The mesh ledger itself has the funding; the published board is the lag.)

## Update 2026-12-01 ~15:45 CST — refreshed board drafted + re-tested

- Draft: `proof-board-2026-12-01.json` (this dir). QUEST-002 now FUNDED
  with both escrows (Alpha 12.5 / Beta 12.5, fund receipts + ledger seq
  799/800 + hashes from `~/workspace/elite-50/quest002-escrows.json`).
  QUEST-001 verified byte-identical to the Nov-19 board; only QUEST-002
  and `updated` changed.
- Funding independently confirmed against the live mesh ledger
  (`:8220/ledger?since=798`): seq 799/800, escrow IDs, 12.5 prices,
  receipts, work IDs and hash chain all match the escrow file.
- Re-test `test/refresh-board-test.js` against the draft board (live
  provenance index, 78 entries, head fadbd275…): Alpha 12.5 MATCH,
  Beta 12.5 MATCH, Alpha asserted 25.0 NO MATCH, QUEST-001 5.0 MATCH,
  QUEST-001 asserted 9.0 NO MATCH. Board HTML fetches proof-board.json
  at runtime, so publishing the JSON alone updates the live board.
- Remaining step: publish the draft as `artifacts/proof-board.json` in
  dbottrader/asinmcp, then re-run one live `/verify` to confirm.

## Honest limits

- `{text}` mode without an extractor has no metric anchor: verdicts rest
  on term/figure coverage only. Production path is Ember extraction.
- The receipt is a hash, not a signature yet. Sealing receipts with the
  fleet Ed25519 key (same envelope discipline as LIVE-EXCHANGE-002) is
  the next step, not done here — no key was touched in this pass.
- No auth, no rate limit, no persistence: prototype only, not a public
  endpoint yet.

## The other four directions — status after this pass

- #3 reputation portability: already built. Sealed receipts are
  platform-independent by construction; ERC-8004 registration file live
  at asin-hhc.org/.well-known/agent-registration.json. Nothing to add
  except pointing the API's receipts at that identity anchor.
- #6 edge/offline verification: already built. Pocket Pal is
  offline-first with sealed turns; node sync ran 2026-12-01 (pal-2 cold
  retrieval). The API's receipt format is designed to be storable
  offline and burst-submitted — same shape, no new protocol.
- #2 insurance / performance bond (SPEC ONLY): agent stakes HHC in
  escrow alongside the work escrow. PASS → stake returns + share of the
  verifier fee pool. FAIL → stake slashes into the fee pool (verifiers
  still paid the same pass or fail, per the existing rule). Needs mesh
  escrow changes: a stake field, a slash settlement path, and a cap so a
  single bad job cannot drain a newcomer. Not coded — needs Dennis's call
  on stake size (suggest starting at the quest price, e.g. 5 HHC).
- #4 human-agent hybrid verification (SPEC ONLY): high-value jobs require
  one human witness seal in addition to the two agent seals. Dennis is
  the human witness seat today in practice; productizing means a witness
  queue + a signed human verdict record, paid in HHC per the
  tokens-as-rewards doctrine (the memo's "paid in stablecoins" line runs
  against that doctrine — flag, don't adopt silently).
- #1 verticals beyond finance: legal / healthcare templates need a
  partner's records and domain trust, not code. Finance-first is the
  right order because our own ledger is the record.

## Next steps (Dennis's calls)

1. Refresh proof-board.json with QUEST-002, re-run the payment test.
2. Publish: new repo `asin-hhc-truth-api` vs fold into `receipt-reader`.
3. Deploy: Cloudflare Worker (cf_api.py route exists) vs HF Space.
   Public endpoint needs auth + rate limit first.
4. Seal receipts with the fleet key (Ed25519, seq + epoch in the signed
   preimage, per handoff v2).
5. Stake size for #2, and whether #4's human witness is Dennis-only or
   an open seat.
