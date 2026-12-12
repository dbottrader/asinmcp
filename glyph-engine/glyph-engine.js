// ASIN-HHC Glyph Engine v1.0.0 — aionese ASNB/3 encode/decode + ANU-28/hieroglyph lookup.
// Glyphs carry state, payload carries content, seal carries proof.
// hz = 432 + (sha256(payload)[0] % 144)  (checksum, not literal frequency)
// seal = sha256(glyph‖hz‖seq‖prev‖payload)[:16]  (tamper-evidence, not auth/encryption)
// Refuse-to-invent: unknown glyphs return unknown, never a guessed meaning.
export const STATE = { "▲": "task", "●": "verdict", "◐": "uncertainty", "■": "receipt" };
export const STATE_BY_NAME = { task: "▲", verdict: "●", uncertainty: "◐", receipt: "■" };
export const GENESIS_PREV = "0000000000000000";

async function sha256hex(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
}
export async function hzOf(payload) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(payload));
  return 432 + (new Uint8Array(buf)[0] % 144);
}
export async function sealOf(glyph, hz, seq, prev, payload) {
  return (await sha256hex(`${glyph}${hz}${seq}${prev}${payload}`)).slice(0, 16);
}

export async function encode({ payload, glyph, state, seq = 1, prev = GENESIS_PREV } = {}) {
  const g = glyph || STATE_BY_NAME[state] || "▲";
  if (!STATE[g]) return { ok: false, error: "E_UNKNOWN_GLYPH", detail: `Unknown — ${g} is not in the ASNB/3 state set (▲ task, ● verdict, ◐ uncertainty, ■ receipt). I won't invent a meaning.` };
  if (typeof payload !== "string" || !payload) return { ok: false, error: "E_PARSE", detail: "payload must be non-empty string" };
  if (payload.includes("⟦ASNB/3⟧") || payload.includes("⟦/ASNB⟧") || payload.includes("\r"))
    return { ok: false, error: "E_PARSE", detail: "payload contains delimiter or CR" };
  if (!Number.isInteger(seq) || seq < 1) return { ok: false, error: "E_SEQ", detail: "seq must be integer >= 1" };
  if (!/^[0-9a-f]{16}$/.test(prev)) return { ok: false, error: "E_CHAIN", detail: "prev must be 16 lowercase hex" };
  const hz = await hzOf(payload);
  const seal = await sealOf(g, hz, seq, prev, payload);
  const envelope = `⟦ASNB/3⟧ glyph=${g} hz=${hz} seq=${seq} prev=${prev} seal=${seal}\n${payload}\n⟦/ASNB⟧`;
  return { ok: true, envelope, glyph: g, state: STATE[g], hz, seq, prev, seal, payload };
}

const RE = /^⟦ASNB\/3⟧ glyph=(\S+) hz=(\d+) seq=(\d+) prev=([0-9a-f]{16}) seal=([0-9a-f]{16})\n([\s\S]+)\n⟦\/ASNB⟧$/;
export async function decode(envelope) {
  if (typeof envelope !== "string" || envelope.includes("\r"))
    return { ok: false, valid: false, error: "E_PARSE", detail: "non-canonical (CR or not a string)" };
  const m = envelope.match(RE);
  if (!m) return { ok: false, valid: false, error: "E_PARSE", detail: "grammar violation" };
  const [, glyph, hzS, seqS, prev, seal, payload] = m;
  const hz = Number(hzS), seq = Number(seqS);
  if (!STATE[glyph]) return { ok: false, valid: false, error: "E_UNKNOWN_GLYPH", glyph, detail: `Unknown — ${glyph} is not in the ASNB/3 state set. I won't invent a meaning.` };
  const trueHz = await hzOf(payload);
  if (hz !== trueHz) return { ok: false, valid: false, error: "E_HZ_MISMATCH", glyph, state: STATE[glyph], hz, expected_hz: trueHz, seq, prev, seal, payload };
  const trueSeal = await sealOf(glyph, hz, seq, prev, payload);
  if (seal !== trueSeal) return { ok: false, valid: false, error: "E_SEAL_MISMATCH", glyph, state: STATE[glyph], hz, seq, prev, seal, expected_seal: trueSeal, payload };
  return { ok: true, valid: true, verdict: "VALID", glyph, state: STATE[glyph], hz, seq, prev, seal, payload,
           english: `${glyph} = ${STATE[glyph]}. ${payload}` };
}

export function lookup(query, lexicon) {
  if (!query) return { ok: false, error: "E_PARSE", detail: "query required" };
  const q = String(query).trim();
  if (STATE[q]) return { ok: true, glyph: q, kind: "aionese-state", state: STATE[q], status: "resolved" };
  if (STATE_BY_NAME[q.toLowerCase()]) { const g = STATE_BY_NAME[q.toLowerCase()]; return { ok: true, glyph: g, kind: "aionese-state", state: q.toLowerCase(), status: "resolved" }; }
  const anu = (lexicon?.anu28 || []).find(e => e.glyph === q || (e.name && e.name.toLowerCase() === q.toLowerCase()));
  const hiero = (lexicon?.hieroglyphs || []).find(e => e.glyph === q);
  const nameOnly = (lexicon?.name_only || []).find(e => e.name && e.name.toLowerCase() === q.toLowerCase());
  if (anu || hiero || nameOnly) return { ok: true, glyph: q.length <= 2 ? q : (anu?.glyph || null),
    anu28: anu || null, hieroglyph: hiero || null, name_only: nameOnly || null,
    note: anu && anu.status !== "resolved" ? "attested-only: no evidenced meaning; refuse-to-invent" : undefined };
  return { ok: false, error: "E_UNKNOWN_GLYPH", detail: `Unknown — ${q} is not in the ASNB/3 state set, ANU-28 lexicon, or hieroglyph record. I won't invent a meaning.` };
}
