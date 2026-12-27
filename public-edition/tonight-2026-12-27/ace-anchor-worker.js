// ace-anchor — Sigsum-inspired witnessed transparency log for Ace hardening anchors.
// Append-only, hash-chained entries in D1. An entry becomes an anchor only with
// THRESHOLD distinct seat APPROVE attestations. Token-gated (ACE_RECOVERY_TOKEN).
// Bindings: DB (d1 ace-anchor-log), ACE_RECOVERY_TOKEN (secret_text).
const THRESHOLD = 3;

async function sha256hex(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
}
const json = (obj, status = 200) => new Response(JSON.stringify(obj), {
  status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
});

export default {
  async fetch(request, env) {
    const path = new URL(request.url).pathname;
    const db = env.DB;
    // PUBLIC read-only endpoints (four-measures converged 2026-12-24): head scalars +
    // paginated log export for the off-VM checker. Entries are seat-visible record —
    // payloads, hashes, attestations; no secrets exist in this log.
    if (request.method === "GET" && path.endsWith("/anchor/head-public")) {
      const hr = await db.prepare("SELECT v FROM meta WHERE k='head'").first();
      const h = JSON.parse(hr.v);
      const top = await db.prepare("SELECT prev_head FROM entries WHERE entry_seq=?").bind(h.count).first();
      return json({ count: h.count, head_hash: h.head_hash, bundle_seq: h.bundle_seq, prev_head: top ? top.prev_head : null });
    }
    if (request.method === "GET" && path.endsWith("/anchor/export")) {
      const u = new URL(request.url);
      const from = Math.max(1, parseInt(u.searchParams.get("from") || "1", 10));
      const to = Math.min(from + 499, parseInt(u.searchParams.get("to") || String(from + 499), 10));
      const { results } = await db.prepare(
        "SELECT * FROM entries WHERE status NOT IN ('PENDING','SUPERSEDED') AND entry_seq BETWEEN ? AND ? ORDER BY entry_seq")
        .bind(from, to).all();
      const { results: sup } = await db.prepare(
        "SELECT * FROM entries WHERE status='SUPERSEDED' AND entry_seq BETWEEN ? AND ? ORDER BY entry_seq")
        .bind(from, to).all();
      return json({ from, to, entries: results.map(r => ({ ...r, attestations: JSON.parse(r.attestations) })), superseded: sup.map(r => ({ ...r, attestations: JSON.parse(r.attestations) })) });
    }
    const auth = request.headers.get("Authorization") || "";
    // Dual-secret overlap (key rotation, converged 2026-12-24): CURRENT or PREV
    // (accept-only) tokens are both valid during the overlap window.
    const ok = (env.ACE_RECOVERY_TOKEN && auth === `Bearer ${env.ACE_RECOVERY_TOKEN}`) ||
               (env.ACE_RECOVERY_TOKEN_PREV && auth === `Bearer ${env.ACE_RECOVERY_TOKEN_PREV}`);
    if (!ok) {
      return json({ error: "unauthorized" }, 401);
    }
    const headRow = await db.prepare("SELECT v FROM meta WHERE k='head'").first();
    const head = JSON.parse(headRow.v);
    const pendingRow = await db.prepare(
      "SELECT * FROM entries WHERE status='PENDING' ORDER BY entry_seq DESC LIMIT 1").first();
    const toEntry = (r) => r ? { ...r, attestations: JSON.parse(r.attestations) } : null;

    if (request.method === "GET" && path.endsWith("/anchor/head")) return json(head);
    if (request.method === "GET" && path.endsWith("/anchor/log")) {
      const { results } = await db.prepare(
        "SELECT * FROM entries WHERE status NOT IN ('PENDING','SUPERSEDED') ORDER BY entry_seq").all();
      const { results: sup } = await db.prepare(
        "SELECT * FROM entries WHERE status='SUPERSEDED' ORDER BY entry_seq").all();
      return json({ head, entries: results.map(toEntry), pending: toEntry(pendingRow), superseded: sup.map(toEntry) });
    }
    // SUPERSEDE (committee round stall-fix, converged 2026-12-25): a PENDING candidate
    // with ZERO attestations may be retired without touching the chain — status flips to
    // SUPERSEDED, the row stays visible (log/export carry it in a separate list, never
    // in the replayed entries), head untouched, audit note recorded in basis.
    if (request.method === "POST" && path.endsWith("/anchor/supersede")) {
      const body = await request.json();
      if (!pendingRow) return json({ error: "no pending candidate" }, 404);
      const entry = toEntry(pendingRow);
      if (body.entry_hash && entry.entry_hash !== body.entry_hash) return json({ error: "entry_hash mismatch" }, 400);
      if (entry.attestations.length !== 0) return json({ error: "candidate has attestations; cannot supersede" }, 409);
      const note = JSON.stringify({ superseded_at: new Date().toISOString(), superseded_by: body.by || "ace", reason: body.reason || "" });
      await db.prepare("UPDATE entries SET status='SUPERSEDED', basis=? WHERE entry_seq=?")
        .bind(note, entry.entry_seq).run();
      entry.status = "SUPERSEDED"; entry.basis = note;
      return json({ entry });
    }
    if (request.method === "POST" && path.endsWith("/anchor/candidate")) {
      const body = await request.json();
      if (!body.payload || !body.manifest_sha256 || !body.bundle_seq) return json({ error: "missing fields" }, 400);
      if (pendingRow) return json({ error: "a pending candidate already exists", pending: toEntry(pendingRow) }, 409);
      // entry_seq must clear SUPERSEDED rows too (they keep their seq): allocate MAX+1.
      const maxRow = await db.prepare("SELECT MAX(entry_seq) AS m FROM entries").first();
      const entrySeq = Math.max(head.count, maxRow && maxRow.m ? maxRow.m : 0) + 1;
      const entryHash = await sha256hex(`${head.head_hash}\n${body.payload}\n${body.manifest_sha256}`);
      const entry = {
        entry_seq: entrySeq, bundle_seq: body.bundle_seq, payload: body.payload,
        manifest_sha256: body.manifest_sha256, prev_head: head.head_hash,
        entry_hash: entryHash, status: "PENDING", attestations: [],
        created_at: new Date().toISOString(),
      };
      await db.prepare("INSERT INTO entries(entry_seq,bundle_seq,payload,manifest_sha256,prev_head,entry_hash,status,attestations,basis,created_at) VALUES (?,?,?,?,?,?, 'PENDING','[]','',?)")
        .bind(entrySeq, entry.bundle_seq, entry.payload, entry.manifest_sha256, entry.prev_head, entryHash, entry.created_at).run();
      return json(entry, 201);
    }
    if (request.method === "POST" && path.endsWith("/anchor/bootstrap")) {
      if (head.count !== 0) return json({ error: "log not empty" }, 409);
      if (pendingRow) return json({ error: "pending candidate exists" }, 409);
      const body = await request.json();
      const entryHash = await sha256hex(`${head.head_hash}\n${body.payload}\n${body.manifest_sha256}`);
      const entry = {
        entry_seq: 1, bundle_seq: body.bundle_seq, payload: body.payload,
        manifest_sha256: body.manifest_sha256, prev_head: head.head_hash,
        entry_hash: entryHash, status: "ANCHORED_BOOTSTRAP", basis: body.basis || "",
        attestations: body.attestations || [], created_at: new Date().toISOString(),
      };
      await db.prepare("INSERT INTO entries(entry_seq,bundle_seq,payload,manifest_sha256,prev_head,entry_hash,status,attestations,basis,created_at) VALUES (1,?,?,?,?,?,'ANCHORED_BOOTSTRAP',?,?,?)")
        .bind(entry.bundle_seq, entry.payload, entry.manifest_sha256, entry.prev_head, entryHash,
              JSON.stringify(entry.attestations), entry.basis, entry.created_at).run();
      const newHead = { count: 1, head_hash: entryHash, bundle_seq: entry.bundle_seq };
      await db.prepare("UPDATE meta SET v=? WHERE k='head'").bind(JSON.stringify(newHead)).run();
      return json({ entry, head: newHead }, 201);
    }
    if (request.method === "POST" && path.endsWith("/anchor/attest")) {
      const body = await request.json();
      if (!pendingRow) return json({ error: "no pending candidate" }, 404);
      const entry = toEntry(pendingRow);
      if (entry.entry_hash !== body.entry_hash) return json({ error: "entry_hash mismatch" }, 400);
      if (body.verdict !== "APPROVE") return json({ error: "only APPROVE is recorded in v1" }, 400);
      if (!entry.attestations.some(a => a.seat === body.seat)) {
        entry.attestations.push({ seat: body.seat, verdict: "APPROVE", ref: body.ref || "", at: new Date().toISOString() });
      }
      if (entry.attestations.length >= THRESHOLD) {
        entry.status = "ANCHORED";
        await db.prepare("UPDATE entries SET status='ANCHORED', attestations=? WHERE entry_seq=?")
          .bind(JSON.stringify(entry.attestations), entry.entry_seq).run();
        const newHead = { count: entry.entry_seq, head_hash: entry.entry_hash, bundle_seq: entry.bundle_seq };
        await db.prepare("UPDATE meta SET v=? WHERE k='head'").bind(JSON.stringify(newHead)).run();
        return json({ entry, head: newHead });
      }
      await db.prepare("UPDATE entries SET attestations=? WHERE entry_seq=?")
        .bind(JSON.stringify(entry.attestations), entry.entry_seq).run();
      return json({ entry, needed: THRESHOLD - entry.attestations.length });
    }
    return json({ error: "not found" }, 404);
  },
};
