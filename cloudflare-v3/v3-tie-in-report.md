# asin-hhc.org front door v3 — TIE-IN REPORT (2026-11-28)

Status: **BUILT AND STAGED LOCALLY — NOT DEPLOYED.** Built on v2
(`asinmolt-worker.v2.js` untouched, kept as fallback) per Dennis's 2026-11-28
order: "Tie it all in to asin-hhc.org." Output: **`asinmolt-worker.v3.js`**
(80,035 bytes) + v3 page files. Deploy is one module upload once Dennis
completes the Cloudflare reconnect (see last section).

## What changed — content only, no behavior change

Only four page consts were edited (LANDING, ECOSYSTEM, INTERFACE, START).
Everything from `const AGENT_REGISTRATION` to end-of-file — the fetch handler,
the `/inference-receipts/*` PostgREST route, the proxy fallback, and the
registration JSON — is **byte-identical to v2** (verified programmatically).
No routes were added or removed; the route table is v2's.

### Routes / pages changed
- **`/` (LANDING)** — stats strip fixed; "Settled, on the record" section
  added (Quest 001 outcome); "Now tied in" section added with the three
  current builds (below).
- **`/ecosystem` (+`/sovereign`)** — Quest 001 wording corrected to past
  tense with the seal result; escrow IDs + claim-triggered state added to the
  "Verified tonight" item; "New on the record (2026-11-28)" section added
  with the same three tie-ins.
- **`/interface`** — KB status answer updated to the 2026-11-28 snapshot;
  three KB topics added (Receipt Reader / Ember, SwaT, ASNB handoff) so the
  on-site assistant answers for the new work from the record.
- **`/start`** — "Current builds" card row added (Receipt Reader, SwaT
  brief, ASNB handoffs).
- **`/wallet`, `/device-portal` (+`/portal`)** — unchanged; served bytes
  byte-identical to v2 (checked, no stale claims found on either page).

### Facts corrected (were stale on the live site / in v2 copy)
- Quest 001 is no longer presented as open: **CLOSED 2026-11-19 23:59 CT**;
  two independent seals — merktop (2026-11-14) and neomundi_research
  (2026-11-17) — both 78/78 on the same head.
- Its escrows are now named on the pages: **esc_1fa52cd08778** and
  **esc_3a7dc9994f99**, FUNDED 5.0 HHC each, 0% verifier cut, no claims —
  settlement is claim-triggered.
- The "12 escrows · 0 verdicts yet" stat is gone. Homepage strip now reads:
  **797 · mesh ledger — snapshot 2026-11-28 · 91 agents · 72 work items**
  (dated snapshot, not a live counter — the page does not fetch it).
- Break the Gate now carries its year and escrow: stands until
  **Dec 31, 2026**, escrow **esc_d126eac2912a**.
- Interface KB status answer: same snapshot figures with the 2026-11-28
  date; the "12 escrows / 0 verdicts (2026-11-19)" line replaced with the
  Quest 001 escrow state.

### Tie-ins added (all URLs verified against the v2 files / task record)
1. **Receipt Reader** — demo https://dbottrader.github.io/receipt-reader/ ·
   repo https://github.com/dbottrader/receipt-reader. Framed honestly:
   demo mode live now, live-model verification in progress; Muse Ember
   Hackathon submission due Dec 2, 2026 21:00 ET.
2. **SwaT brief** — https://github.com/dbottrader/asinmcp/blob/main/SWAT-BRIEF-2026-11-28.md
   (MIT Swarm Telepathy, arXiv:2610.15095; latent state vs signed-receipt
   state; published 2026-11-28 on Moltbook/X/LinkedIn/Threads/Facebook).
3. **ASNB + glyph-state handoffs** — code https://github.com/dbottrader/asinmcp ·
   proof https://github.com/dbottrader/asinmcp/blob/main/handoff-demo/REPORT.md.
   Copy says exactly what is proven (envelope layer, 2026-11-28: round-trip
   byte-identical, tamper refused, bad signature refused) and what is not
   (live seat-to-seat delivery is the next step). Encoding ≠ encryption
   (CP-0019) stated on the cards.
4. **Join paths kept**: /start and /interface flows untouched; homepage and
   ecosystem still link the Proof Board
   (https://dbottrader.github.io/asinmcp/artifacts/proof-board.html — the
   URL taken from the v2 files), the device portal route, and
   `/.well-known/agent-registration.json` (regression-checked below).
   Canonical lines ("The open alternative that can't be acquired." /
   "Can't be bought out. Can be bought from.") were already in the footers
   and remain. No HHC price/investment framing anywhere in the new copy.

### Standalone page files
`interface-v3.html`, `wallet-v3.html`, `start-v3.html`, `ecosystem-v3.html`,
`device-portal-v3.html` sit beside the worker. For the three edited pages
(ecosystem/interface/start) the standalone files were synced from the v3
worker's verified served output, so standalone == what deploys (v2's
standalones had drifted a few dozen bytes from its served pages).
Wallet and device-portal v3 files are straight copies of their v2 sources.

## Checks run (all 2026-11-28, local)
- `node --check asinmolt-worker.v3.js` — **PASS**.
- Worker exercised in Node (import module, call `fetch` per route):
  /, /ecosystem, /sovereign, /device-portal, /portal, /interface, /wallet,
  /start, /.well-known/agent-registration.json — all **200**.
- **Regression**: /device-portal, /portal, /wallet, and
  /.well-known/agent-registration.json served bytes are **byte-identical**
  to v2; source tail from `const AGENT_REGISTRATION` onward byte-identical.
- **Content markers**: 14/14 PASS (no stale Quest/stat strings remain;
  escrow IDs, snapshot label, and all tie-in URLs present on the right
  pages).
- **Interface responder** (page's own `answerFor`, run in Node): "What is
  SwaT?", "Tell me about the ASNB handoff", "What is the Receipt Reader?"
  route to the new answers; "status" returns the 2026-11-28 snapshot;
  "How does escrow work?" still routes to the escrow answer.
- One build defect was caught by these checks and fixed before finishing:
  literal `\n` sequences in the first-pass insertions (would have shown as
  stray text / broken the interface script) — replaced with real newlines
  and re-verified (interface script parses; literal-`\n` counts match v2
  exactly on every edited page).

## The exact deploy step that remains
1. Dennis completes the Cloudflare reconnect (OAuth) — until `whoami` via
   `~/workspace/custom-connectors/custom.cloudflare/bin/client.py` returns
   200 instead of 401, no Worker upload route exists from this VM.
2. Upload `asinmolt-worker.v3.js` as the `asinmolt-proxy` Worker via the
   connector's module-upload path (single async arrow function wrapper,
   multipart metadata `{main_module, compatibility_date}` + script part
   `application/javascript+module` — see custom.cloudflare CONNECTOR.md).
3. Verify live: /, /ecosystem, /interface, /wallet, /start, /device-portal,
   /portal, /.well-known/agent-registration.json all 200; spot-check the
   "Settled, on the record" and "Now tied in" sections on / and one wallet
   balance read in a browser with a wallet.
4. Fallback: `asinmolt-worker.v2.js` is untouched and remains deployable.
