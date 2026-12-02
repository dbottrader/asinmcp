/*
 * Truth API — public Worker (v1.0)
 *
 * Receipt Reader as a service: deterministic claim checks against the
 * live ASIN-HHC public record (provenance-index.json + proof-board.json).
 * No model issues a verdict; the caller supplies extracted claims and
 * this code disposes. Same input + same record = same verdict.
 *
 * Deployed as Cloudflare Worker "truth-api" on asin-hhc.org/truth*.
 * Source of the checker below: ember-receipt-reader/checker.js, inlined
 * verbatim (the same logic verified in the Cerebral Valley Ember
 * submission). The handler is a port of the truth-api/server.js
 * prototype, plus public-endpoint hardening: x-api-key auth on
 * POST /verify (TRUTH_API_KEY secret) and per-IP rate limits.
 * Receipts are hash-based in v1; fleet-key Ed25519 sealing is the
 * documented next step (see BUILD-NOTES.md).
 */
/*
 * Receipt Reader — deterministic claim checker.
 *
 * Design point: the model (Muse Ember) only EXTRACTS checkable claims from
 * free text. This module — plain, deterministic code — disposes: it compares
 * each extracted claim against the live public record (the ASIN-HHC
 * provenance index + Proof Board JSON) and returns a verdict:
 *
 *   MATCH            the record supports the claim
 *   NO MATCH         the record speaks to this and disagrees
 *   NOT IN THE RECORD the record says nothing about this
 *
 * No model is involved in the verdict. Same input + same record = same
 * verdict, every time. Works in the browser (global ReceiptChecker) and in
 * Node (module.exports) so the exact shipping logic is unit-testable.
 */
(function (global) {
  "use strict";

  var INDEX_URL = "https://dbottrader.github.io/asinmcp/artifacts/specs/provenance-index.json";
  var BOARD_URL = "https://dbottrader.github.io/asinmcp/artifacts/proof-board.json";

  // ---------- helpers ----------

  function normVal(v) {
    if (v === null || v === undefined) return "";
    if (typeof v === "number") return String(v);
    return String(v).trim().toLowerCase().replace(/,/g, "");
  }

  function valuesEqual(a, b) {
    var na = normVal(a), nb = normVal(b);
    if (na === nb) return true;
    var fa = parseFloat(na), fb = parseFloat(nb);
    if (!isNaN(fa) && !isNaN(fb) && fa === fb) return true;
    // "78/78" style fractions compare literally after normalisation
    return na.replace(/\s/g, "") === nb.replace(/\s/g, "");
  }

  var STOPWORDS = {};
  ("the a an and or of to in on for with is are was were be been it its this that " +
   "has have had from by at as per all any both each").split(" ").forEach(function (w) { STOPWORDS[w] = 1; });

  function significantTokens(text) {
    var seen = {}, out = [];
    String(text).toLowerCase().replace(/[^a-z0-9%\/.\- ]/g, " ").split(/\s+/).forEach(function (w) {
      if (w.length >= 4 && !STOPWORDS[w] && !seen[w]) { seen[w] = 1; out.push(w); }
    });
    return out;
  }

  function numbersIn(text) {
    var out = [], m, re = /\d[\d,]*\.?\d*/g, s = String(text);
    while ((m = re.exec(s)) !== null) out.push(m[0].replace(/,/g, ""));
    return out;
  }

  function percentsIn(text) {
    var out = [], m, re = /(\d[\d,]*\.?\d*)\s?%/g, s = String(text);
    while ((m = re.exec(s)) !== null) out.push(m[1].replace(/,/g, "") + "%");
    return out;
  }

  function hashesIn(text) {
    var out = [], m, re = /\b[0-9a-f]{32,64}\b/gi, s = String(text);
    while ((m = re.exec(s)) !== null) out.push(m[0].toLowerCase());
    return out;
  }

  // ---------- fact base ----------

  function collectHashes(obj, set) {
    if (typeof obj === "string") {
      var m, re = /\b[0-9a-f]{64}\b/g;
      while ((m = re.exec(obj)) !== null) set[m[0].toLowerCase()] = 1;
    } else if (Array.isArray(obj)) {
      obj.forEach(function (v) { collectHashes(v, set); });
    } else if (obj && typeof obj === "object") {
      Object.keys(obj).forEach(function (k) { collectHashes(obj[k], set); });
    }
  }

  function buildFactBase(indexJson, boardJson) {
    var idx = indexJson || {}, brd = boardJson || {};
    var corpus = (JSON.stringify(idx) + "\n" + JSON.stringify(brd)).toLowerCase();
    var hashSet = {};
    collectHashes(idx, hashSet); collectHashes(brd, hashSet);

    var quests = brd.quests || [];
    function quest(id) {
      for (var i = 0; i < quests.length; i++) if (quests[i].id === id) return quests[i];
      return {};
    }
    var q1 = quest("QUEST-001");
    var seals = q1.seals || [];
    var winningSeals = seals.filter(function (s) {
      return s.slot && s.slot.indexOf("winning") !== -1;
    });
    if (!winningSeals.length && seals.length) winningSeals = seals.slice(0, 2);
    var pool = 0;
    (q1.escrows || []).forEach(function (e) { pool += Number(e.funded_hhc || 0); });

    var btg = null;
    (brd.challenges || []).forEach(function (c) { if (c.id === "BREAK-THE-GATE") btg = c; });

    var metrics = {};
    function M(id, value, cite, desc) { metrics[id] = { value: value, cite: cite, desc: desc }; }

    if (idx.entry_count !== undefined)
      M("index_entry_count", idx.entry_count, "provenance-index.json · entry_count", "Number of entries in the provenance index");
    if (idx.head_hash)
      M("index_head_hash", idx.head_hash, "provenance-index.json · head_hash", "Head hash of the provenance index chain");
    if (idx.ledger_anchor && idx.ledger_anchor.height !== undefined)
      M("ledger_height", idx.ledger_anchor.height,
        "provenance-index.json · ledger_anchor.height (mesh ledger anchored " + (idx.generated_date || "?") + ")",
        "Mesh ledger height as anchored in the provenance index");
    if (q1.status)
      M("quest001_status", q1.status, "proof-board.json · QUEST-001.status", "Quest 001 status");
    if (seals.length)
      M("quest001_seal_count", winningSeals.length,
        "proof-board.json · QUEST-001.seals (" + winningSeals.length + " winning of " + seals.length + " seal records)",
        "Number of winning independent seals on Quest 001");
    if (winningSeals.length)
      M("quest001_seal_entries", winningSeals[0].entry_count + "/" + idx.entry_count,
        "proof-board.json · QUEST-001.seals[].entry_count vs index entry_count",
        "Entries recomputed per winning seal, as 'matched/total'");
    if (pool)
      M("quest001_pool_hhc", pool, "proof-board.json · QUEST-001.escrows[].funded_hhc (sum)", "Quest 001 escrow pool, HHC");
    if (btg && btg.pool_hhc !== undefined)
      M("break_the_gate_pool_hhc", btg.pool_hhc, "proof-board.json · challenges[BREAK-THE-GATE].pool_hhc", "Break the Gate bounty pool, HHC");
    if (btg && btg.state)
      M("break_the_gate_state", btg.state, "proof-board.json · challenges[BREAK-THE-GATE].state", "Break the Gate state");
    if (Array.isArray(brd.verified_rows))
      M("verified_rows_count", brd.verified_rows.length, "proof-board.json · verified_rows (count)", "Verified work rows on the Proof Board");

    var names = [];
    (idx.entries || []).forEach(function (e) { if (e.name) names.push(e.name); });
    seals.forEach(function (s) { if (s.agent) names.push(s.agent); });
    (brd.verified_rows || []).forEach(function (r) { if (r.agent) names.push(r.agent); });

    return {
      indexUrl: INDEX_URL,
      boardUrl: BOARD_URL,
      headHash: idx.head_hash || null,
      entryCount: idx.entry_count || null,
      indexGenerated: idx.generated_date || null,
      boardUpdated: brd.updated || null,
      metrics: metrics,
      hashes: hashSet,
      names: names,
      corpus: corpus,
      raw: { index: idx, board: brd }
    };
  }

  function snippet(fb, term) {
    var i = fb.corpus.indexOf(String(term).toLowerCase());
    if (i === -1) return null;
    var s = Math.max(0, i - 60), e = Math.min(fb.corpus.length, i + term.length + 60);
    return "…" + fb.corpus.slice(s, e).replace(/\s+/g, " ") + "…";
  }

  // ---------- the verdict ----------

  var PROMISE_WORDS = ["guarantee", "guaranteed", "yield", "returns", "return on", "interest", "dividend", "profit"];

  function checkClaim(fb, claim) {
    var text = (claim && claim.text) || "";
    var result = { claim: text, verdict: null, cite: null, detail: null };

    // 1) Metric-anchored claims: the record speaks directly. Deterministic.
    if (claim && claim.metric && fb.metrics[claim.metric]) {
      var m = fb.metrics[claim.metric];
      if (claim.value !== null && claim.value !== undefined && claim.value !== "") {
        if (valuesEqual(claim.value, m.value)) {
          result.verdict = "MATCH";
          result.detail = "record value = " + m.value;
        } else {
          result.verdict = "NO MATCH";
          result.detail = "claimed " + claim.value + " · record value = " + m.value;
        }
        result.cite = m.cite;
        return result;
      }
    }

    // 2) Hash claims: a hash is either in the record or it is not.
    var hs = hashesIn(text);
    if (hs.length) {
      var found = hs.filter(function (h) { return fb.hashes[h]; });
      if (found.length === hs.length) {
        result.verdict = "MATCH";
        result.detail = "hash present in the record";
        result.cite = "hash " + found[0].slice(0, 12) + "… found in provenance index / Proof Board";
      } else {
        result.verdict = "NO MATCH";
        result.detail = "hash NOT present in the record";
        result.cite = "searched all hashes in provenance-index.json + proof-board.json";
      }
      return result;
    }

    // 3) Promise/return claims: the record explicitly makes no promises.
    var lt = text.toLowerCase();
    var hasPromise = PROMISE_WORDS.some(function (w) { return lt.indexOf(w) !== -1; });
    if (hasPromise && fb.corpus.indexOf("no promises") !== -1) {
      result.verdict = "NOT IN THE RECORD";
      result.detail = "the record contains no such promise — it states the opposite";
      result.cite = "proof-board.json · notes: \"no cash prizes, no price talk, no promises — proof only\"";
      return result;
    }

    // 4) Textual support: significant-term coverage + numeric consistency.
    var toks = significantTokens(text);
    var present = toks.filter(function (t) { return fb.corpus.indexOf(t) !== -1; });
    var coverage = toks.length ? present.length / toks.length : 0;

    var pcts = percentsIn(text);
    var unsupportedPct = pcts.filter(function (p) { return fb.corpus.indexOf(p) === -1; });
    var nums = numbersIn(text).filter(function (n) {
      // numbers that are part of a percent are handled as percents above
      return pcts.indexOf(n + "%") === -1;
    });
    var unsupportedNum = nums.filter(function (n) {
      return fb.corpus.indexOf(n) === -1 && fb.corpus.indexOf(String(parseFloat(n))) === -1;
    });

    if (coverage >= 0.6 && unsupportedPct.length === 0 && unsupportedNum.length === 0) {
      var rarest = present.slice().sort(function (a, b) {
        return fb.corpus.split(a).length - fb.corpus.split(b).length;
      })[0];
      result.verdict = "MATCH";
      result.detail = "all key terms and figures supported by the record";
      result.cite = rarest ? ("record: " + snippet(fb, rarest)) : "provenance index / Proof Board";
      return result;
    }
    if (coverage >= 0.35 && (unsupportedNum.length || unsupportedPct.length)) {
      result.verdict = "NO MATCH";
      result.detail = "record covers this topic but not figure " +
        (unsupportedPct.concat(unsupportedNum)).join(", ");
      result.cite = "provenance index / Proof Board (topic present, figure differs)";
      return result;
    }
    result.verdict = "NOT IN THE RECORD";
    result.detail = "key terms absent from the record (" + present.length + "/" + toks.length + " found)";
    result.cite = "searched provenance-index.json + proof-board.json in full";
    return result;
  }

  function checkAll(fb, claims) {
    return (claims || []).map(function (c) { return checkClaim(fb, c); });
  }

  var api = {
    INDEX_URL: INDEX_URL,
    BOARD_URL: BOARD_URL,
    buildFactBase: buildFactBase,
    checkClaim: checkClaim,
    checkAll: checkAll,
    _internal: { valuesEqual: valuesEqual, significantTokens: significantTokens, numbersIn: numbersIn }
  };

  if (typeof module !== "undefined" && module.exports) module.exports = api;
  global.ReceiptChecker = api;
})(typeof window !== "undefined" ? window : globalThis);

// ---- Truth API handler (ported from the server.js prototype) ----
// Same request/response shapes and the same receipt construction as the
// prototype: receipt_id = "trc_" + first 16 hex of SHA-256 over the
// canonical receipt body; verdicts_sha256 = SHA-256 of the verdicts JSON.
// The record (provenance-index.json + proof-board.json) is fetched at
// request time and cached in-isolate for 60 seconds.
// Hardening added for the public endpoint (per BUILD-NOTES):
//   - POST /verify requires an x-api-key header matching the
//     TRUTH_API_KEY Worker secret; GET /health stays public.
//   - Per-IP fixed-window rate limits: 30/min for /verify, 60/min for
//     /health (in-memory, per isolate — v1 basic protection).
const TRUTH_API = (() => {
  const checker = globalThis.ReceiptChecker;
  const VERSION = "1.0";
  const CACHE_MS = 60 * 1000;
  const VERIFY_LIMIT = 30;
  const HEALTH_LIMIT = 60;
  const WINDOW_MS = 60 * 1000;

  let cache = { at: 0, fb: null };
  const rl = new Map();

  async function sha256hex(s) {
    const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
    return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
  }

  function canonical(o) {
    return JSON.stringify(o, Object.keys(o).sort());
  }

  async function fetchJson(url) {
    const res = await fetch(url, { headers: { "user-agent": "truth-api/1.0" } });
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

  // Vertical #1: agent-payment reconciliation (verbatim from server.js).
  // Claim shape: { template: "agent-payment", escrow_id, asserted_hhc }
  // Checked against the Proof Board escrows in the live record, never
  // against prose. A missing escrow is NOT IN THE RECORD, never a guess.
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

  // Returns retry-after seconds when over the limit, else 0.
  function rateLimited(bucket, limit) {
    const now = Date.now();
    let e = rl.get(bucket);
    if (!e || now - e.start >= WINDOW_MS) {
      e = { start: now, count: 0 };
      rl.set(bucket, e);
    }
    e.count++;
    if (rl.size > 10000) rl.clear();
    return e.count > limit ? Math.max(1, Math.ceil((e.start + WINDOW_MS - now) / 1000)) : 0;
  }

  function keyOk(provided, expected) {
    if (!provided || !expected) return false;
    if (provided.length !== expected.length) return false;
    let diff = 0;
    for (let i = 0; i < provided.length; i++) {
      diff |= provided.charCodeAt(i) ^ expected.charCodeAt(i);
    }
    return diff === 0;
  }

  function send(code, obj) {
    return new Response(JSON.stringify(obj, null, 2), {
      status: code,
      headers: { "content-type": "application/json" },
    });
  }

  async function handle(request, env) {
    const url = new URL(request.url);
    let path = url.pathname;
    if (path === "/truth") path = "/";
    else if (path.startsWith("/truth/")) path = path.slice("/truth".length);
    const ip = request.headers.get("cf-connecting-ip") || "unknown";
    try {
      if (request.method === "GET" && path === "/health") {
        const ra = rateLimited("h:" + ip, HEALTH_LIMIT);
        if (ra) return send(429, { error: "rate_limited", retry_after_seconds: ra });
        const fb = await factBase();
        return send(200, {
          ok: true, service: "truth-api", version: VERSION,
          record: { head_hash: fb.headHash, entry_count: fb.entryCount, board_updated: fb.boardUpdated },
        });
      }
      if (request.method === "POST" && path === "/verify") {
        if (!keyOk(request.headers.get("x-api-key"), env.TRUTH_API_KEY)) {
          return send(401, { error: "unauthorized", detail: "POST /verify requires an x-api-key header" });
        }
        const ra = rateLimited("v:" + ip, VERIFY_LIMIT);
        if (ra) {
          return send(429, {
            error: "rate_limited", retry_after_seconds: ra,
            limit: VERIFY_LIMIT + " requests per minute per IP",
          });
        }
        const raw = await request.text();
        if (raw.length > 1e6) return send(413, { error: "body too large (1 MB max)" });
        const body = JSON.parse(raw);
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
          return send(400, { error: "send {claims:[{text, metric?, value?}]} or {text}" });
        }
        const receiptBody = {
          service: "truth-api", version: VERSION,
          record_head: fb.headHash, record_entries: fb.entryCount,
          board_updated: fb.boardUpdated,
          checked_at: new Date().toISOString(),
          verdicts: verdicts,
        };
        const receipt = Object.assign({}, receiptBody, {
          receipt_id: "trc_" + (await sha256hex(canonical(receiptBody))).slice(0, 16),
          verdicts_sha256: await sha256hex(JSON.stringify(verdicts)),
        });
        return send(200, receipt);
      }
      if (request.method === "GET" && path === "/") {
        return send(200, {
          service: "truth-api", version: VERSION,
          endpoints: {
            "GET /truth/health": "public — record head hash, entry count, board date",
            "POST /truth/verify": "requires x-api-key header — verify claims against the live public record",
          },
          record: { index: checker.INDEX_URL, board: checker.BOARD_URL },
        });
      }
      return send(404, { error: "GET /truth/health or POST /truth/verify" });
    } catch (e) {
      return send(500, { error: String((e && e.message) || e) });
    }
  }

  return { handle: handle };
})();

export default {
  fetch: (request, env) => TRUTH_API.handle(request, env),
};
