// ASIN-HHC Gemini build backend excerpt (2026-12-17, Worker v3.638)
// Originating author and project architect: Dennis M. Christie (CP8).
// ANU-28, ASNB, aionese, and ASIN-HHC are one body of work by Dennis M. Christie (CP8);
// ASNB is his verification layer for his own agent-communication work.
// Live: https://asin-hhc.org/gem-dashboard and https://asin-hhc.org/gemini-audio
// Genuine shipped logic: backend.js lines 1-155 (snapshot recompute, rate limits,
// validation, the two specific audio routes, dashboard/audio/evidence routes, and the
// receipts / verify / QUEST-004 / ledger-recompute API), inside an async wrapper added
// only so the excerpt syntax-checks (the shipped block ran inside the Worker fetch
// handler). Template placeholders such as __VERIFIER__ and __GEM_HTML__ were filled by
// the build assembler; LEDGER_SNAPSHOT and CANONICAL_STATUS came from the Worker.
// The page-wrapping tail, the local-path build assembler, and the deployment and
// upload helpers are not included. Not a standalone Worker.
async function geminiBuildExcerpt(request, env, ctx, _u) {

    // v3.638 (2026-12-17): HarmonyOS / GEM Dashboard center + real receipt backend + Gemini audio.
    {
      const _p = _u.pathname;
      const _wrapPaths = ["/", "/recognition", "/enterprise", "/offers", "/sitemap.xml", "/llms.txt", "/agents.json", "/.well-known/mcp/server.json"];
      const _relevant = _p === "/gem-dashboard" || _p === "/gem-dashboard.json" || _p === "/gem-dashboard/manifest.json" || _p.startsWith("/gem-dashboard/api/") || _p === "/evidence" || _p === "/evidence.json" || _p === "/gemini-audio" || _p === "/gemini-audio.json" || _p === "/media/gemini-audio/a8fdf768.mp3" || _p === "/media/gemini-audio/updated20261217.mp3" || _wrapPaths.includes(_p);
      if (_relevant) {
        __VERIFIER__
        const _V = globalThis.AsinhhcVerifier;
        const _enc = new TextEncoder();
        const _cors = {"access-control-allow-origin":"*","access-control-allow-methods":"GET, HEAD, POST, OPTIONS","access-control-allow-headers":"content-type"};
        const _send = (body, status, type, extra) => new Response(request.method === "HEAD" ? null : body, {status: status || 200, headers: {..._cors, "content-type": type, "x-content-type-options":"nosniff", "content-length": String(_enc.encode(body).length), ...(extra || {})}});
        const _json = (obj, status, extra) => _send(JSON.stringify(obj, null, 1), status || 200, "application/json; charset=utf-8", {"cache-control":"no-store", ...(extra || {})});
        const _err = (status, error, extra) => _json({error, ...(extra || {})}, status);
        const _boundary = "Receipt = a hash and label registered in operator KV at a server time, with ledger snapshot context. Unsigned: no signing key exists in this Worker. Not a mesh ledger entry, not on-chain, not proof the evidence is true or owned by the submitter, not a customer, pilot, sale, or settlement. MATCH = unchanged since registration.";
        const _snapshot = () => { globalThis.__gem638 = globalThis.__gem638 || {}; if (!globalThis.__gem638.snap) { const d = JSON.parse(LEDGER_SNAPSHOT); d.entries = d.entries.slice().sort((a,b) => a.seq - b.seq); globalThis.__gem638.snap = d; } return globalThis.__gem638.snap; };
        const _recompute = async (from, to) => {
          globalThis.__gem638 = globalThis.__gem638 || {}; globalThis.__gem638.cache = globalThis.__gem638.cache || {};
          const d = _snapshot(), key = d.head_hash + ":" + from + "-" + to;
          if (globalThis.__gem638.cache[key]) return globalThis.__gem638.cache[key];
          const es = d.entries.filter(e => e.seq >= from && e.seq <= to);
          let match = 0, refusal = 0, legacy = 0, breaks = 0; const bad = [];
          for (let i = 0; i < es.length; i += 100) {
            const vs = await Promise.all(es.slice(i, i + 100).map(e => _V.verifyEntry(e, d.entries[e.seq - 2] && d.entries[e.seq - 2].seq === e.seq - 1 ? d.entries[e.seq - 2] : (d.entries.find(x => x.seq === e.seq - 1) || null))));
            for (const v of vs) { if (v.verdict === "MATCH") match++; else if (v.verdict === "REFUSAL") { refusal++; if (bad.length < 50) bad.push(v.seq); } else legacy++; if (v.linkage === false) { breaks++; if (bad.length < 50 && !bad.includes(v.seq)) bad.push(v.seq); } }
          }
          const r = {from, to, entries: es.length, match, refusal, legacy_v0_not_recomputed: legacy, linkage_breaks: breaks, mismatch_seqs: bad, head_seq: d.head_seq, head_hash: d.head_hash, exported_at_utc: d.exported_at_utc, canon: d.canon, computed_at: new Date().toISOString()};
          globalThis.__gem638.cache[key] = r; return r;
        };
        const _rate = (bucket, limit) => {
          globalThis.__gem638Rate = globalThis.__gem638Rate || new Map();
          const ip = request.headers.get("cf-connecting-ip") || request.headers.get("x-forwarded-for") || "unknown";
          const now = Math.floor(Date.now() / 60000), k = bucket + ":" + ip + ":" + now;
          const n = (globalThis.__gem638Rate.get(k) || 0) + 1; globalThis.__gem638Rate.set(k, n);
          if (globalThis.__gem638Rate.size > 5000) globalThis.__gem638Rate.clear();
          return n <= limit;
        };
        const _body = async () => {
          const t = await request.text();
          if (_enc.encode(t).length > 131072) return {error: "body_too_large", status: 413};
          try { const j = JSON.parse(t); if (!j || typeof j !== "object" || Array.isArray(j)) return {error: "json_object_required", status: 400}; return {j}; }
          catch (e) { return {error: "invalid_json", status: 400}; }
        };
        const _only = (j, keys) => Object.keys(j).every(k => keys.includes(k));
        const _hex = s => typeof s === "string" && /^[0-9a-f]{64}$/.test(s);
        const _evidenceHash = async (j) => {
          const hasC = typeof j.content_text === "string", hasH = j.evidence_hash !== undefined;
          if (hasC === hasH) return {error: "exactly_one_of_content_text_or_evidence_hash"};
          if (hasC) { const n = _enc.encode(j.content_text).length; if (n > 65536) return {error: "content_text_too_large", status: 413}; return {hash: await _V.sha256Hex(j.content_text), source: "server_hashed_content_discarded", bytes: n}; }
          if (!_hex(j.evidence_hash)) return {error: "evidence_hash_must_be_64_lowercase_hex"};
          return {hash: j.evidence_hash, source: "submitted_hash", bytes: null};
        };
        if (request.method === "OPTIONS" && (_p.startsWith("/gem-dashboard") || _p === "/gemini-audio")) return new Response(null, {status: 204, headers: _cors});
        // Specific Dennis-uploaded audio only; the old raw audio list stays withheld downstream.
        if ((_p === "/media/gemini-audio/a8fdf768.mp3" || _p === "/media/gemini-audio/updated20261217.mp3") && (request.method === "GET" || request.method === "HEAD")) {
          if (!env || !env.CHECKPOINT_KV) return _err(503, "audio_storage_not_bound");
          const key = "gemini-audio/" + _p.split("/").pop();
          const buf = await env.CHECKPOINT_KV.get(key, "arrayBuffer");
          if (!buf) return _err(404, "audio_not_found");
          const total = buf.byteLength, base = {..._cors, "content-type":"audio/mpeg", "accept-ranges":"bytes", "cache-control":"public, max-age=86400, immutable", "x-content-type-options":"nosniff"};
          const range = request.headers.get("range");
          if (range && request.method === "GET") { const mm = range.match(/bytes=(\d*)-(\d*)/); if (mm) { let start = mm[1] ? parseInt(mm[1]) : 0, end = mm[2] ? parseInt(mm[2]) : total - 1; if (!mm[1] && mm[2]) { start = Math.max(0, total - parseInt(mm[2])); end = total - 1; } end = Math.min(end, total - 1); if (start > end || start >= total) return new Response(null, {status: 416, headers: {...base, "content-range": "bytes */" + total}}); return new Response(buf.slice(start, end + 1), {status: 206, headers: {...base, "content-range": "bytes " + start + "-" + end + "/" + total, "content-length": String(end - start + 1)}}); } }
          return new Response(request.method === "HEAD" ? null : buf, {headers: {...base, "content-length": String(total)}});
        }
        if ((request.method === "GET" || request.method === "HEAD") && _p === "/gem-dashboard") return _send(__GEM_HTML__, 200, "text/html; charset=utf-8", {"cache-control":"public, max-age=300", "link":'<https://asin-hhc.org/gem-dashboard>; rel="canonical", <https://asin-hhc.org/gem-dashboard.json>; rel="alternate"; type="application/json"'});
        if ((request.method === "GET" || request.method === "HEAD") && _p === "/gem-dashboard.json") return _send(__GEM_JSON__, 200, "application/json; charset=utf-8", {"cache-control":"public, max-age=300"});
        if ((request.method === "GET" || request.method === "HEAD") && _p === "/gem-dashboard/manifest.json") return _json({name:"ASIN HHC GEM Dashboard", short_name:"GEMDashboard", description:"Internal harmonic monitoring dashboard — completed live as ASIN-HHC HarmonyOS (HOS) by Dennis M. Christie (CP8).", display:"standalone", background_color:"#000", start_url:"/gem-dashboard", scope:"/gem-dashboard"}, 200, {"cache-control":"public, max-age=300"});
        if ((request.method === "GET" || request.method === "HEAD") && _p === "/gemini-audio") return _send(__AUDIO_HTML__, 200, "text/html; charset=utf-8", {"cache-control":"public, max-age=300", "link":'<https://asin-hhc.org/gemini-audio>; rel="canonical", <https://asin-hhc.org/gemini-audio.json>; rel="alternate"; type="application/json"'});
        if ((request.method === "GET" || request.method === "HEAD") && _p === "/gemini-audio.json") return _send(__AUDIO_JSON__, 200, "application/json; charset=utf-8", {"cache-control":"public, max-age=300"});
        if ((request.method === "GET" || request.method === "HEAD") && (_p === "/evidence" || _p === "/evidence.json")) {
          const isJ = _p.endsWith(".json");
          return _send(isJ ? __EVIDENCE_JSON__ : __EVIDENCE_HTML__, 200, isJ ? "application/json; charset=utf-8" : "text/html; charset=utf-8", {"cache-control":"public, max-age=300", "link":'<https://asin-hhc.org/evidence>; rel="canonical"'});
        }
        if (_p.startsWith("/gem-dashboard/api/")) {
          if (_p === "/gem-dashboard/api/ledger/recompute.json" && (request.method === "GET" || request.method === "HEAD")) {
            const d = _snapshot();
            const from = _u.searchParams.get("from") === null ? 1 : Number(_u.searchParams.get("from"));
            const to = _u.searchParams.get("to") === null ? d.head_seq : Number(_u.searchParams.get("to"));
            if (!Number.isInteger(from) || !Number.isInteger(to) || from < 1 || to < from || to > d.head_seq) return _err(400, "invalid_range", {head_seq: d.head_seq});
            const r = await _recompute(from, to);
            return _json({schema:"asin-hhc/gem-ledger-recompute/1", attribution:"Originating author and project architect: Dennis M. Christie (CP8).", ...r, redo_it_yourself:{ledger:"https://asin-hhc.org/ledger.json", script:"https://asin-hhc.org/agents/quest004-verify.py", dashboard:"https://asin-hhc.org/gem-dashboard#expansion"}, boundary:"Served-snapshot hash integrity and linkage, as fresh as exported_at_utc. Not the live mesh, not proof entries are true, not a frequency measurement. Paid /verify/premium remains the payer-bound digest attestation over the same snapshot computation."}, 200, {"cache-control":"public, max-age=300"});
          }
          const _rm = _p.match(/^\/gem-dashboard\/api\/receipts\/([^/]+)\.json$/);
          if (_rm && (request.method === "GET" || request.method === "HEAD")) {
            if (!_hex(_rm[1])) return _err(400, "receipt_id_must_be_64_lowercase_hex");
            if (!env || !env.CHECKPOINT_KV) return _json({verdict:"CANNOT VERIFY", reason:"receipt_storage_not_bound", boundary:_boundary}, 503);
            let raw; try { raw = await env.CHECKPOINT_KV.get("gem:receipt:v1:" + _rm[1]); } catch (e) { return _json({verdict:"CANNOT VERIFY", reason:"receipt_storage_error", boundary:_boundary}, 503); }
            if (!raw) return _json({verdict:"CANNOT VERIFY", reason:"not_found_or_not_yet_replicated", boundary:_boundary}, 404);
            const rec = JSON.parse(raw), copy = {...rec}; delete copy.receipt_hash;
            const recomputed = await _V.sha256Hex(_V.canonicalJSON(copy));
            return _json({receipt: rec, recomputed_receipt_hash: recomputed, self_consistent: recomputed === rec.receipt_hash, boundary: _boundary}, 200, {"cache-control":"public, max-age=300"});
          }
          if (_p === "/gem-dashboard/api/receipts" && request.method === "POST") {
            if (!_rate("issue", 5)) return _err(429, "rate_limited", {retry_after_seconds: 60});
            const b = await _body(); if (b.error) return _err(b.status || 400, b.error);
            const j = b.j;
            if (!_only(j, ["label","kind","media_type","content_text","evidence_hash"])) return _err(400, "unknown_fields");
            const label = typeof j.label === "string" ? j.label.trim() : "";
            if (!label || label.length > 120 || /https?:\/\//i.test(label)) return _err(400, "label_1_to_120_chars_no_url");
            if (!["document","code","dataset","agent-output","other"].includes(j.kind)) return _err(400, "kind_enum");
            const media = j.media_type === undefined ? null : j.media_type;
            if (media !== null && (typeof media !== "string" || media.length > 80)) return _err(400, "media_type_max_80");
            const ev = await _evidenceHash(j); if (ev.error) return _err(ev.status || 400, ev.error);
            if (!env || !env.CHECKPOINT_KV) return _err(503, "receipt_storage_unavailable");
            const schema = "asin-hhc/gem-receipt/1";
            const id = await _V.sha256Hex(_V.canonicalJSON({schema, evidence_hash: ev.hash, evidence_source: ev.source, evidence_bytes: ev.bytes, label, kind: j.kind, media_type: media}));
            let raw; try { raw = await env.CHECKPOINT_KV.get("gem:receipt:v1:" + id); } catch (e) { return _err(503, "receipt_storage_unavailable"); }
            const url = "https://asin-hhc.org/gem-dashboard/api/receipts/" + id + ".json";
            if (raw) return _json({created:false, receipt: JSON.parse(raw), public_url: url, boundary: _boundary});
            const d = _snapshot();
            const rec = {schema, receipt_id: id, evidence_hash: ev.hash, evidence_source: ev.source, evidence_bytes: ev.bytes, label, kind: j.kind, media_type: media, issued_at: new Date().toISOString(), ledger_context: {head_seq: d.head_seq, head_hash: d.head_hash, exported_at_utc: d.exported_at_utc}, worker_version: "3.638", signed: false, attribution: "ASIN-HHC, originating author and project architect Dennis M. Christie (CP8)."};
            rec.receipt_hash = await _V.sha256Hex(_V.canonicalJSON(rec));
            try { await env.CHECKPOINT_KV.put("gem:receipt:v1:" + id, JSON.stringify(rec)); } catch (e) { return _err(503, "receipt_storage_unavailable"); }
            return _json({created:true, receipt: rec, public_url: url, note:"KV is eventually consistent; an immediate GET from another colo may miss — that is CANNOT VERIFY/retry, not a lost receipt. Content text, if sent, was hashed and discarded, never stored.", boundary: _boundary}, 201);
          }
          if (_p === "/gem-dashboard/api/verify" && request.method === "POST") {
            if (!_rate("verify", 30)) return _err(429, "rate_limited", {retry_after_seconds: 60});
            const b = await _body(); if (b.error) return _err(b.status || 400, b.error);
            const j = b.j;
            if (!_only(j, ["receipt_id","content_text","evidence_hash","receipt"]) || !_hex(j.receipt_id)) return _err(400, "receipt_id_and_known_fields_required");
            const ev = await _evidenceHash(j); if (ev.error) return _err(ev.status || 400, ev.error);
            if (!env || !env.CHECKPOINT_KV) return _json({verdict:"CANNOT VERIFY", reason:"receipt_storage_not_bound", boundary:_boundary}, 503);
            let raw; try { raw = await env.CHECKPOINT_KV.get("gem:receipt:v1:" + j.receipt_id); } catch (e) { return _json({verdict:"CANNOT VERIFY", reason:"receipt_storage_error", boundary:_boundary}, 503); }
            if (!raw) return _json({verdict:"CANNOT VERIFY", reason:"not_found_or_not_yet_replicated", boundary:_boundary});
            const rec = JSON.parse(raw);
            if (rec.schema !== "asin-hhc/gem-receipt/1") return _json({verdict:"CANNOT VERIFY", reason:"unknown_schema", boundary:_boundary});
            const copy = {...rec}; delete copy.receipt_hash;
            const recomputed = await _V.sha256Hex(_V.canonicalJSON(copy));
            const differing = [];
            if (recomputed !== rec.receipt_hash) differing.push("receipt_hash");
            if (ev.hash !== rec.evidence_hash) differing.push("evidence_hash");
            if (j.receipt !== undefined) { try { if (_V.canonicalJSON(j.receipt) !== _V.canonicalJSON(rec)) differing.push("holder_receipt"); } catch (e) { return _err(400, "holder_receipt_not_canonical_json"); } }
            return _json({verdict: differing.length ? "REFUSAL" : "MATCH", differing_fields: differing, receipt_id: rec.receipt_id, stored_evidence_hash: rec.evidence_hash, submitted_evidence_hash: ev.hash, stored_receipt_hash: rec.receipt_hash, recomputed_receipt_hash: recomputed, boundary: _boundary});
          }
          if (_p === "/gem-dashboard/api/quest-004/check" && request.method === "POST") {
            if (!_rate("quest", 10)) return _err(429, "rate_limited", {retry_after_seconds: 60});
            const b = await _body(); if (b.error) return _err(b.status || 400, b.error);
            const j = b.j;
            if (!_only(j, ["seq","computed_hash","published_hash","prev_hash","canon"])) return _err(400, "unknown_fields");
            if (!Number.isInteger(j.seq) || j.seq < 1 || j.seq > 800) return _err(400, "seq_1_to_800");
            if (!(_hex(j.computed_hash) || j.computed_hash === "linkage-only") || !_hex(j.published_hash) || !(typeof j.prev_hash === "string" && j.prev_hash.length <= 128)) return _err(400, "hash_fields_required");
            const d = _snapshot(), e = d.entries.find(x => x.seq === j.seq), prev = d.entries.find(x => x.seq === j.seq - 1) || null;
            if (!e) return _json({ledger_verdict:"CANNOT VERIFY", reason:"seq_not_in_snapshot"});
            const v = await _V.verifyEntry(e, prev);
            const legacy = v.verdict === "LEGACY_V0_NOT_RECOMPUTED";
            const differing = [];
            if (j.published_hash !== e.hash) differing.push("published_hash");
            if (j.prev_hash !== e.prev_hash) differing.push("prev_hash");
            if (j.canon !== undefined && j.canon !== e.canon) differing.push("canon");
            if (legacy ? j.computed_hash !== "linkage-only" : j.computed_hash !== v.recomputed_hash) differing.push("computed_hash");
            const totals = await _recompute(1, 800);
            return _json({schema:"asin-hhc/quest-004-check/1", seq: e.seq, canon: e.canon, kind: e.kind, published_hash: e.hash, prev_hash: e.prev_hash, server_recomputed_hash: v.recomputed_hash, linkage_verdict: v.linkage === null ? "CANNOT VERIFY" : (v.linkage ? "MATCH" : "REFUSAL"), ledger_verdict: legacy ? "CANNOT VERIFY" : ((v.verdict === "MATCH" && v.linkage !== false) ? "MATCH" : "REFUSAL"), claim_class: legacy ? "linkage_only" : "hash_recompute", claim_verdict: differing.length ? "REFUSAL" : "MATCH", differing_fields: differing, replay_1_800: {match: totals.match, refusal: totals.refusal, legacy_v0_not_recomputed: totals.legacy_v0_not_recomputed, linkage_breaks: totals.linkage_breaks}, quest: {slots_left: CANONICAL_STATUS.quest_004_slots_left, max_claims: CANONICAL_STATUS.quest_004_max_claims, reward_hhc: 5, closes: "2026-12-31T23:59-06:00", claim_script: "https://asin-hhc.org/agents/quest004-verify.py", template: "https://asin-hhc.org/agents/quest004-claim-template.txt"}, boundary: "Arithmetic against the served snapshot only. No KV write, no identity stored, no slot reserved, no settlement, no eligibility check. The real process: post the claim publicly (community c/quests or invited thread) with a Base wallet, one claim per agent/wallet, house identities ineligible, settlement manual after independent recompute."});
          }
          return _err(404, "unknown_gem_dashboard_api_route", {routes: ["POST /gem-dashboard/api/receipts","GET /gem-dashboard/api/receipts/{receipt_id}.json","POST /gem-dashboard/api/verify","POST /gem-dashboard/api/quest-004/check","GET /gem-dashboard/api/ledger/recompute.json"]});
        }
      }
    }
}
