/*
 * Truth API — Receipt Reader as a service (prototype, stdlib-only Node).
 *
 * Built 2026-12-01 from Dennis's order "Let's build it then some
 * exceed expectations" on the six-direction market memo (2026-12-01).
 *
 * Memo direction #5 (Receipt Reader as a SaaS "Truth API") + direction #1
 * first vertical (finance: agent-payment reconciliation against the
 * Proof Board escrows). Directions #3 and #6 are already built elsewhere
 * (portable sealed receipts + ERC-8004; Pocket Pal offline-first).
 * Directions #2 (performance bond / stake-slashing) and #4 (human
 * hybrid verification) are specified in BUILD-NOTES.md, not coded here —
 * they need mesh escrow changes, not an API wrapper.
 *
 * Design, unchanged from the Ember submission: no model issues a verdict.
 * The caller supplies extracted claims (Ember extraction, or the caller's
 * own extractor); deterministic checker.js disposes against the live
 * public record (provenance-index.json + proof-board.json). Same input +
 * same record = same verdict. Every response carries a receipt: the
 * SHA-256 of the canonical verdict JSON plus the record head hash, so a
 * third party can re-run the check and compare.
 *
 * No keys, no spend, no state on disk. Record is cached 5 minutes.
 */
"use strict";
const http = require("http");
const crypto = require("crypto");
const checker = require("../ember-receipt-reader/checker.js");

const PORT = process.env.TRUTH_API_PORT ? parseInt(process.env.TRUTH_API_PORT, 10) : 8787;
const CACHE_MS = 5 * 60 * 1000;

let cache = { at: 0, fb: null };

async function fetchJson(url) {
  const res = await fetch(url, { headers: { "user-agent": "truth-api/0.1" } });
  if (!res.ok) throw new Error("fetch " + url + " -> HTTP " + res.status);
  return res.json();
}

async function factBase() {
  const now = Date.now();
  if (cache.fb && now - cache.at < CACHE_MS) return cache.fb;
  const [idx, brd] = await Promise.all([
    fetchJson(checker.INDEX_URL),
    fetchJson(checker.BOARD_URL),
  ]);
  cache = { at: now, fb: checker.buildFactBase(idx, brd) };
  return cache.fb;
}

function sha256(s) {
  return crypto.createHash("sha256").update(s, "utf8").digest("hex");
}

function canonical(o) {
  return JSON.stringify(o, Object.keys(o).sort());
}

// --- Vertical #1: agent-payment reconciliation ---------------------------
// Claim shape: { template: "agent-payment", escrow_id, asserted_hhc }
// Checked against the Proof Board escrows in the live record (not against
// prose). A missing escrow is NOT IN THE RECORD, never a guess.
function checkPayment(fb, claim) {
  const escrows = [];
  const quests = (fb.raw.board && fb.raw.board.quests) || {};
  Object.values(quests).forEach((q) => {
    (q.escrows || []).forEach((e) => escrows.push(e));
  });
  const found = escrows.find((e) => e.escrow_id === claim.escrow_id);
  const base = {
    claim: "escrow " + claim.escrow_id + " holds " + claim.asserted_hhc + " HHC",
    template: "agent-payment",
    cite: "proof-board.json · quests[].escrows[] (board updated " + (fb.boardUpdated || "unknown") + ")",
  };
  if (!found) {
    return Object.assign(base, {
      verdict: "NOT IN THE RECORD",
      detail: "no escrow " + claim.escrow_id + " in the Proof Board as published; board updated " +
        (fb.boardUpdated || "unknown") + " — a newer escrow may simply not be published yet",
    });
  }
  const funded = Number(found.funded_hhc);
  const asserted = Number(claim.asserted_hhc);
  if (funded === asserted) {
    return Object.assign(base, {
      verdict: "MATCH",
      detail: "funded_hhc = " + funded + " · state = " + (found.state || "unknown"),
    });
  }
  return Object.assign(base, {
    verdict: "NO MATCH",
    detail: "claimed " + asserted + " HHC · record funded_hhc = " + funded + " · state = " + (found.state || "unknown"),
  });
}

function send(res, code, obj) {
  const body = JSON.stringify(obj, null, 2);
  res.writeHead(code, { "content-type": "application/json" });
  res.end(body);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let chunks = [];
    req.on("data", (c) => { chunks.push(c); if (Buffer.concat(chunks).length > 1e6) req.destroy(); });
    req.on("end", () => resolve(Buffer.concat(chunks).toString("utf8")));
    req.on("error", reject);
  });
}

const server = http.createServer(async (req, res) => {
  try {
    if (req.method === "GET" && req.url === "/health") {
      const fb = await factBase();
      return send(res, 200, {
        ok: true, service: "truth-api", version: "0.1",
        record: { head_hash: fb.headHash, entry_count: fb.entryCount, board_updated: fb.boardUpdated },
      });
    }
    if (req.method === "POST" && req.url === "/verify") {
      const body = JSON.parse(await readBody(req));
      const fb = await factBase();
      let verdicts;
      if (Array.isArray(body.claims)) {
        // Template claims are routed to their vertical; plain claims go to the checker.
        verdicts = body.claims.map((c) =>
          c && c.template === "agent-payment" ? checkPayment(fb, c) : checker.checkClaim(fb, c));
      } else if (typeof body.text === "string" && body.text.trim()) {
        // No extractor supplied: each sentence is checked as plain text.
        // Honest limit: without Ember extraction there is no metric anchor,
        // so verdicts rest on term/figure coverage only.
        verdicts = body.text.split(/(?<=[.!?])\s+/).filter(Boolean)
          .map((s) => checker.checkClaim(fb, { text: s }));
      } else {
        return send(res, 400, { error: "send {claims:[{text, metric?, value?}]} or {text}" });
      }
      const receiptBody = {
        service: "truth-api", version: "0.1",
        record_head: fb.headHash, record_entries: fb.entryCount,
        board_updated: fb.boardUpdated,
        checked_at: new Date().toISOString(),
        verdicts: verdicts,
      };
      const receipt = Object.assign({}, receiptBody, {
        receipt_id: "trc_" + sha256(canonical(receiptBody)).slice(0, 16),
        verdicts_sha256: sha256(JSON.stringify(verdicts)),
      });
      return send(res, 200, receipt);
    }
    return send(res, 404, { error: "GET /health or POST /verify" });
  } catch (e) {
    return send(res, 500, { error: String(e && e.message || e) });
  }
});

if (require.main === module) {
  server.listen(PORT, () => console.log("truth-api listening on :" + PORT));
}
module.exports = { server, checkPayment };
