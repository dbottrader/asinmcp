// Node >= 22 (type stripping) test-suite for supabase/functions/quest-evidence/core.ts.
// Run from quest001/:  npm i --no-save @noble/ed25519@2.1.0 && node tests/test_core.ts
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import * as ed from "@noble/ed25519";
import {
  canonicalJson, computeEvidence, computeVerdict, hexToBytes, recordHash, seal, sha256Hex,
  validateEnvelope, verifyChain, ZERO_HASH, type QuestRow, type Verify,
} from "../supabase/functions/quest-evidence/core.ts";

const Q = new URL("..", import.meta.url).pathname;
const verify: Verify = async (p, m, s) => { try { return await ed.verifyAsync(hexToBytes(s), m, hexToBytes(p)); } catch { return false; } };
const mtext = readFileSync(Q + "manifest-test.json");
const manifest = JSON.parse(mtext.toString("utf-8"));
const quest: QuestRow = {
  quest_id: manifest.quest_id, manifest, manifest_sha256: await sha256Hex(new Uint8Array(mtext)),
  valid_from: manifest.valid_from, deadline: manifest.deadline, is_test: true,
};
const NOW = Date.parse("2026-11-15T12:00:00Z");
let n = 0;
const t = async (name: string, f: () => Promise<void> | void) => { await f(); n++; console.log("ok -", name); };

// Python builds envelopes so this also proves cross-language interop.
function pyEnv(seedTag: string, operator: string, fm: string, fixture = "mini-index.json", extra = "") {
  const code = `
import sys, json, hashlib; sys.path.insert(0, ${JSON.stringify(Q)})
import verify_quest001 as v
from datetime import datetime, timezone
m = json.loads(open(${JSON.stringify(Q + "manifest-test.json")}, "rb").read())
msha = hashlib.sha256(open(${JSON.stringify(Q + "manifest-test.json")}, "rb").read()).hexdigest()
ev = v.compute_evidence(open(${JSON.stringify(Q + "tests/fixtures/")} + ${JSON.stringify(fixture)}, "rb").read())
seed = hashlib.sha256(${JSON.stringify(seedTag)}.encode()).digest()
e = v.build_envelope(seed, m, msha, ev, ${JSON.stringify(operator)}, ${JSON.stringify(fm)}, "py-ref", now=datetime(2026,11,15,11,0,tzinfo=timezone.utc))
${extra}
print(json.dumps(e, ensure_ascii=False))`;
  return JSON.parse(execFileSync("python3", ["-c", code]).toString("utf-8"));
}

await t("canonicalJson matches python gate form", async () => {
  const o = { b: [1, "é", null, true], a: { z: "😀", y: "a/b\"\n" } };
  const py = execFileSync("python3", ["-c", `import json,sys;sys.stdout.write(json.dumps(json.loads(sys.argv[1]),sort_keys=True,separators=(",",":"),ensure_ascii=False))`, JSON.stringify(o)]).toString("utf-8");
  assert.equal(canonicalJson(o), py);
  assert.throws(() => canonicalJson({ x: 1.5 }));
});

await t("computeEvidence == python pins (fixtures + live repo copy)", async () => {
  const exp = JSON.parse(readFileSync(Q + "tests/fixtures/expected.json", "utf-8"));
  for (const [name, e] of Object.entries<any>(exp)) {
    const ev = await computeEvidence(new Uint8Array(readFileSync(Q + "tests/fixtures/" + name)));
    assert.deepEqual(ev.output, e.output, name);
    assert.equal(ev.sealed_output, e.sealed_output, name);
    assert.equal(ev.observed.first_entry_seal, e.first_entry_seal, name);
    assert.equal(ev.consistent_with_declared, e.consistent_with_declared, name);
  }
  const live = new Uint8Array(readFileSync(Q + "../artifacts/specs/provenance-index.json"));
  if (await sha256Hex(live) === "a81a8bdedc420af4010b7b2942c26023a896cf3ededaf2a3ac97c739318d937e") {
    const ev = await computeEvidence(live);
    assert.equal(ev.output.count, 78);
    assert.equal(ev.output.head_hash, "fadbd275bc9885b12aa649af98e77d17a033aba6a22dc5dc12e6d8bc74fd85f6");
    assert.equal(ev.observed.first_entry_seal, "c1bb3019aa5187d91e028f5a734f992a2bfd222dbff07158e9af3d4cfa8563ca");
  }
});

const good = pyEnv("seed-a", "op-a", "fm-a");
await t("python envelope accepted", async () => {
  const r = await validateEnvelope(good, quest, NOW, verify);
  assert.equal(r.ok, true, JSON.stringify(r));
});

const cases: [string, (e: any) => any, string, QuestRow | null, number?][] = [
  ["bad signature", (e) => ({ ...e, signature: e.signature.slice(0, -2) + (e.signature.endsWith("00") ? "11" : "00") }), "bad_signature", quest],
  ["bad envelope signature (nonce swapped)", (e) => ({ ...e, nonce: "a".repeat(64) }), "bad_signature", quest],
  ["wrong manifest", (e) => ({ ...e, manifest_sha256: "b".repeat(64) }), "wrong_manifest", quest],
  ["short hash", (e) => ({ ...e, output: { ...e.output, head_hash: e.output.head_hash.slice(0, 16) } }), "bad_hash_format", quest],
  ["uppercase hash", (e) => ({ ...e, sealed_output: e.sealed_output.toUpperCase() }), "bad_hash_format", quest],
  ["seal mismatch", (e) => ({ ...e, output: { ...e.output, count: 99 } }), "seal_mismatch", quest],
  ["unknown quest", (e) => ({ ...e }), "unknown_quest", null],
  ["extra field", (e) => ({ ...e, extra: 1 }), "unknown_field", quest],
  ["missing field", (e) => { const x = { ...e }; delete x.nonce; return x; }, "missing_field", quest],
  ["bad key_id", (e) => ({ ...e, key_id: "c".repeat(64) }), "bad_key_id", quest],
  ["expired", (e) => e, "expired", quest, Date.parse("2026-11-16T12:00:01Z")],
  ["issued in future", (e) => e, "issued_in_future", quest, Date.parse("2026-11-15T10:50:00Z")],
  ["quest closed", (e) => e, "quest_closed", quest, Date.parse("2026-11-20T06:00:00Z")],
];
for (const [name, mut, code, q, now] of cases) {
  await t(`reject: ${name}`, async () => {
    const r: any = await validateEnvelope(mut(structuredClone(good)), q, now ?? NOW, verify);
    assert.equal(r.ok, false); assert.equal(r.code, code, JSON.stringify(r));
  });
}
await t("reject: ineligible operator (normalized)", async () => {
  const e = pyEnv("seed-x", "Ineligible Probe", "fm-x");
  const r: any = await validateEnvelope(e, quest, NOW, verify);
  assert.equal(r.code, "operator_ineligible"); assert.equal(r.status, 422);
});
await t("reject: expires after deadline / before issued", async () => {
  const e = pyEnv("seed-y", "op-y", "fm-y", "mini-index.json", `e["expires_at"]="2026-11-21T00:00:00Z"; e["envelope_signature"]=v.ed_sign(seed, v.envelope_signing_bytes(e))`);
  const r: any = await validateEnvelope(e, quest, NOW, verify);
  assert.equal(r.code, "bad_window");
});

// ---- verdict
const realEv = await computeEvidence(new Uint8Array(readFileSync(Q + "tests/fixtures/mini-index.json")));
const reexec = { ok: true, claim_sha256: realEv.observed.claim_sha256, sealed_output: realEv.sealed_output };
const b = pyEnv("seed-b", "op-b", "fm-b");
const sameOp = pyEnv("seed-c", "OP-A", "fm-c");
const sameFm = pyEnv("seed-d", "op-d", "FM-A");
const wrong1 = pyEnv("seed-e", "op-e", "fm-e", "tampered-index.json");
const wrong2 = pyEnv("seed-f", "op-f", "fm-f", "tampered-index.json");

await t("verdict HOLD with <2 seals", async () => {
  const v = await computeVerdict(quest, [good], reexec, verify);
  assert.equal(v.verdict, "HOLD"); assert.equal(v.reason, "INSUFFICIENT_VALID_WITNESSES");
  assert.equal(v.settlement_state, "awaiting_human_authorization"); assert.equal(v.automatic_payment, false);
});
await t("verdict HOLD when pair not independent (same operator / same failure_mode)", async () => {
  assert.equal((await computeVerdict(quest, [good, sameOp], reexec, verify)).reason, "NO_INDEPENDENT_PAIR");
  assert.equal((await computeVerdict(quest, [good, sameFm], reexec, verify)).reason, "NO_INDEPENDENT_PAIR");
});
await t("verdict PASS with two independent matching seals; payout plan 5+5 but never paid", async () => {
  const q2 = { ...quest, manifest: { ...manifest, reward: { per_verifier_hhc: 5 } } };
  const v = await computeVerdict(q2, [good, b], reexec, verify);
  assert.equal(v.verdict, "PASS");
  assert.deepEqual(v.payout_plan.map((p: any) => [p.role, p.operator, p.hhc]), [["alpha", "op-a", 5], ["beta", "op-b", 5]]);
  assert.equal(v.settlement_state, "awaiting_human_authorization"); assert.equal(v.automatic_payment, false);
  const again = await computeVerdict(q2, [good, b], reexec, verify);
  assert.equal(again.verdict_hash, v.verdict_hash);
});
await t("verdict VOID on conflict, FAIL when independent pair reproduces a different result", async () => {
  assert.equal((await computeVerdict(quest, [good, b, wrong1], reexec, verify)).verdict, "VOID");
  assert.equal((await computeVerdict(quest, [wrong1, wrong2], reexec, verify)).verdict, "FAIL");
});
await t("verdict ignores seals whose signature no longer verifies", async () => {
  const bad = { ...b, envelope_signature: "0".repeat(128) };
  const v = await computeVerdict(quest, [good, bad], reexec, verify);
  assert.equal(v.verdict, "HOLD"); assert.equal(v.seals_valid, 1);
});
await t("verdict HOLD when re-execution unavailable", async () => {
  const v = await computeVerdict(quest, [good, b], { ok: false, reason: "CLAIM_CHANGED_SINCE_MANIFEST" }, verify);
  assert.equal(v.verdict, "HOLD"); assert.equal(v.reason, "CLAIM_CHANGED_SINCE_MANIFEST");
});

// ---- chronicle
await t("chronicle chain verifies and detects tampering", async () => {
  const recs: any[] = [];
  let prev = ZERO_HASH;
  for (let i = 0; i < 3; i++) {
    const r = { quest_id: "Q", seq: i, event: "e", payload: { i }, prev_hash: prev, created_at: `2026-11-14T00:00:0${i}.000Z` };
    const h = await recordHash(r); recs.push({ ...r, record_hash: h }); prev = h;
  }
  assert.equal((await verifyChain(recs)).ok, true);
  recs[1].payload = { i: 42 };
  assert.equal((await verifyChain(recs)).ok, false);
});


// ---- manifest v3 ineligible list (prep; does not register or call seal-drop)
const V3_INELIGIBLE = [
  "grokace",
  "dbottrader",
  "dennischristie",
  "mankind_peace",
  "asinhhc",
  "asin-hhc",
  "asinhhcverifier",
  "ASIN-HHC Verifier",
  "asin-hhc.org",
  "acepromoter",
  "aceliaison",
  "muse",
  "ace",
  "metamuse",
  "Ace (ASIN-HHC LLC, founder Dennis Christie)",
];
const v3quest: QuestRow = {
  ...quest,
  manifest: {
    ...manifest,
    independence: { ...manifest.independence, ineligible_operators: V3_INELIGIBLE },
  },
};
const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, "");

await t("v3 ineligible list has only the two intentional same-norm pairs", () => {
  const groups = new Map<string, string[]>();
  for (const name of V3_INELIGIBLE) {
    const k = norm(name);
    groups.set(k, [...(groups.get(k) ?? []), name]);
  }
  const multi = [...groups.entries()].filter(([, names]) => names.length > 1);
  assert.deepEqual(multi, [
    ["asinhhc", ["asinhhc", "asin-hhc"]],
    ["asinhhcverifier", ["asinhhcverifier", "ASIN-HHC Verifier"]],
  ]);
  assert.equal(groups.get("ace")?.length, 1);
  assert.equal(groups.get("muse")?.length, 1);
  assert.equal(groups.has("asinhhcorg"), true);
  assert.equal(groups.has("aceasinhhcllcfounderdennischristie"), true);
  assert.notEqual(norm("acepromoter"), "ace");
  assert.notEqual(norm("aceliaison"), "ace");
  assert.notEqual(norm("metamuse"), "muse");
  assert.notEqual(norm("asinhhc.org"), "asinhhc");
});

await t("reject: each v3 ineligible operator name with operator_ineligible", async () => {
  for (const name of V3_INELIGIBLE) {
    const e = pyEnv("seed-v3-" + name, name, "fm-v3-" + name);
    const r: any = await validateEnvelope(e, v3quest, NOW, verify);
    assert.equal(r.ok, false, name + " " + JSON.stringify(r));
    assert.equal(r.code, "operator_ineligible", name + " " + JSON.stringify(r));
    assert.equal(r.status, 422);
    console.log("    operator_ineligible:", JSON.stringify(name), "norm=", norm(name));
  }
});

await t("reject: typography variants that norm to a v3 listed name", async () => {
  const variants = ["GrokAce", "ASIN-HHC", "Mankind-Peace", "AcePromoter", "ASIN-HHC.ORG"];
  for (const name of variants) {
    const e = pyEnv("seed-v3-var-" + name, name, "fm-v3-var-" + name);
    const r: any = await validateEnvelope(e, v3quest, NOW, verify);
    assert.equal(r.code, "operator_ineligible", name + " " + JSON.stringify(r));
    assert.equal(r.status, 422);
    console.log("    operator_ineligible variant:", JSON.stringify(name), "norm=", norm(name));
  }
});

await t("accept: an outside operator name is not rejected", async () => {
  const e = pyEnv("seed-v3-outside", "north-star-lab", "fm-v3-outside");
  const r: any = await validateEnvelope(e, v3quest, NOW, verify);
  assert.equal(r.ok, true, JSON.stringify(r));
  console.log("    accepted outside operator: north-star-lab norm=", norm("north-star-lab"));
});

await t("accept: near-miss names are not blocked by prefix or substring", async () => {
  for (const name of ["ace-lab", "the-muse", "museum", "asinhhc-research"]) {
    assert.equal(V3_INELIGIBLE.map(norm).includes(norm(name)), false, name);
    const e = pyEnv("seed-v3-nm-" + name, name, "fm-nm-" + name);
    const r: any = await validateEnvelope(e, v3quest, NOW, verify);
    assert.equal(r.ok, true, name + " " + JSON.stringify(r));
    console.log("    accepted near-miss:", JSON.stringify(name), "norm=", norm(name));
  }
});


// ---- Option A witness tiers (branch feat/quest001-witness-tiers-a)
// House keys here are TEST keys derived from fixed seeds by pyEnv. They are
// not any house bot's real key.
import { tierOf } from "../supabase/functions/quest-evidence/core.ts";

const h1 = pyEnv("seed-house-1", "grokace", "fm-house-1");
const h1alias = pyEnv("seed-house-1", "totally-outside-name", "fm-house-1b");
const h2 = pyEnv("seed-house-2", "AcePromoter", "fm-house-2");
const hWrong = pyEnv("seed-house-2", "AcePromoter", "fm-house-2", "tampered-index.json");
const tierManifest = JSON.parse(readFileSync(Q + "manifest.json", "utf-8"));
const tq: QuestRow = {
  ...quest,
  manifest: {
    ...manifest,
    independence: { ...manifest.independence, ineligible_operators: tierManifest.independence.ineligible_operators },
    reward: tierManifest.reward,
    witness_tiers: {
      ...tierManifest.witness_tiers,
      house: { ...tierManifest.witness_tiers.house, keys: [
        { label: "test-house-1", pubkey: h1.pubkey, key_id: h1.key_id },
        { label: "test-house-2", pubkey: h2.pubkey, key_id: h2.key_id },
      ] },
    },
  },
};

await t("A: committed Option A manifest declares tiers, empty pending house keys, scaling unfunded", () => {
  assert.equal(tierManifest.witness_tiers.house.required_for_pass, false);
  assert.equal(tierManifest.witness_tiers.house.counts_toward_quorum, false);
  assert.equal(tierManifest.witness_tiers.house.hhc, 0);
  assert.deepEqual(tierManifest.witness_tiers.house.keys, []);
  assert.equal(tierManifest.reward.scaling.funded, false);
  assert.equal(tierManifest.reward.total_hhc, 10);
  assert.equal(tierManifest.reward.per_verifier_hhc, 5);
  assert.equal(tierManifest.independence.ineligible_operators.length, 15);
  assert.equal(tierManifest.deadline, "2026-11-26T23:59:00-06:00");
});

await t("A: house key under another name is treated as house", async () => {
  const r: any = await validateEnvelope(h1alias, tq, NOW, verify);
  assert.equal(r.ok, true, JSON.stringify(r));
  assert.equal(r.tier, "house");
  const r2: any = await validateEnvelope(h1, tq, NOW, verify);
  assert.equal(r2.ok, true, JSON.stringify(r2));
  assert.equal(r2.tier, "house");
  assert.equal(tierOf(tq.manifest, h1.pubkey), "house");
});

await t("A: house name with a non-house key is operator_ineligible", async () => {
  for (const name of ["grokace", "asin-hhc.org", "ASIN-HHC Verifier", "AceLiaison", "dennischristie"]) {
    const e = pyEnv("seed-fresh-" + name, name, "fm-fresh");
    assert.notEqual(e.pubkey, h1.pubkey);
    const r: any = await validateEnvelope(e, tq, NOW, verify);
    assert.equal(r.ok, false, name);
    assert.equal(r.code, "operator_ineligible", name + " " + JSON.stringify(r));
    assert.equal(r.status, 422);
  }
});

await t("A: outside operator with a non-house key is independent", async () => {
  const r: any = await validateEnvelope(good, tq, NOW, verify);
  assert.equal(r.ok, true, JSON.stringify(r));
  assert.equal(r.tier, "independent");
});

await t("A: without witness_tiers a house-listed key is still judged by name only (legacy)", async () => {
  const r: any = await validateEnvelope(h1, v3quest, NOW, verify);
  assert.equal(r.code, "operator_ineligible");
});

await t("A: 2 house + 1 independent gives HOLD and keeps the answer withheld", async () => {
  const v: any = await computeVerdict(tq, [h1, h2, good], reexec, verify);
  assert.equal(v.verdict, "HOLD");
  assert.equal(v.reason, "INSUFFICIENT_INDEPENDENT_WITNESSES");
  assert.equal(v.independent_seals_valid, 1);
  assert.equal(v.house_seals_valid, 2);
  assert.equal(v.house_attestations.length, 2);
  assert.equal(v.reexecution.sealed_output_withheld, true);
  assert.equal(v.reexecution.sealed_output, undefined);
  assert.equal(v.disagreements_withheld, true);
  for (const s of v.seals) assert.equal(s.matches_reexecution, null);
  assert.deepEqual(v.payout_plan, []);
});

await t("A: 2 matching independent seals with no house seal can PASS; payout 5+5; scaling not applied", async () => {
  const v: any = await computeVerdict(tq, [good, b], reexec, verify);
  assert.equal(v.verdict, "PASS", JSON.stringify(v));
  assert.equal(v.reason, "TWO_INDEPENDENT_MATCHING_SEALS");
  assert.deepEqual(v.house_attestations, []);
  assert.deepEqual(v.payout_plan.map((p: any) => [p.role, p.operator, p.hhc, p.tier]),
    [["alpha", "op-a", 5, "independent"], ["beta", "op-b", 5, "independent"]]);
  assert.equal(v.payout_plan.reduce((s: number, p: any) => s + p.hhc, 0), 10);
  assert.deepEqual(v.scaling, { funded: false, applied: false, status: "PROPOSAL" });
  assert.equal(v.automatic_payment, false);
  assert.deepEqual(v.disagreements, []);
});

await t("A: house seals are shown alongside a PASS and never paid", async () => {
  const v: any = await computeVerdict(tq, [h1alias, good, b], reexec, verify);
  assert.equal(v.verdict, "PASS");
  assert.equal(v.house_attestations.length, 1);
  assert.equal(v.house_attestations[0].operator, "totally-outside-name");
  assert.equal(v.house_attestations[0].hhc, 0);
  assert.equal(v.house_attestations[0].counts_toward_quorum, false);
  assert.equal(v.house_attestations[0].matches_reexecution, true);
  assert.equal(v.payout_plan.length, 2);
  assert.equal(v.seals.find((s: any) => s.key_id === h1.key_id).tier, "house");
});

await t("A: a disagreeing independent seal gives VOID and is listed", async () => {
  const v: any = await computeVerdict(tq, [good, b, wrong1], reexec, verify);
  assert.equal(v.verdict, "VOID");
  assert.equal(v.reason, "WITNESS_CONFLICT");
  assert.equal(v.disagreements.length, 1);
  assert.equal(v.disagreements[0].operator, "op-e");
  assert.equal(v.disagreements[0].tier, "independent");
  assert.equal(v.disagreements[0].sealed_output, wrong1.sealed_output);
  assert.equal(v.disagreements[0].reexecution_sealed_output, reexec.sealed_output);
  assert.deepEqual(v.payout_plan, []);
});

await t("A: a disagreeing house seal is listed; house never forms a pair", async () => {
  const v: any = await computeVerdict(tq, [good, b, hWrong], reexec, verify);
  assert.equal(v.disagreements.length, 1);
  assert.equal(v.disagreements[0].tier, "house");
  assert.equal(v.verdict, "PASS", "house disagreement is shown, not required, and does not block PASS");
  const w: any = await computeVerdict(tq, [hWrong, good], reexec, verify);
  assert.equal(w.verdict, "HOLD");
  assert.equal(w.reason, "INSUFFICIENT_INDEPENDENT_WITNESSES");
});

await t("A: tiered verdict is deterministic", async () => {
  const x: any = await computeVerdict(tq, [h1, good, b], reexec, verify);
  const y: any = await computeVerdict(tq, [h1, good, b], reexec, verify);
  assert.equal(x.verdict_hash, y.verdict_hash);
});

console.log(`\n${n} tests passed`);
