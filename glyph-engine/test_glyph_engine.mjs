import { encode, decode, lookup, hzOf } from "./glyph-engine.js";
import { readFileSync } from "fs";
const lex = JSON.parse(readFileSync(new URL("./lexicon.json", import.meta.url)));
let pass = 0, fail = 0;
const t = (name, cond) => { cond ? pass++ : (fail++, console.log("FAIL", name)); };
// corpus worked example seq 950 (AIONESE-SPEC §9)
const corpus = "⟦ASNB/3⟧ glyph=▲ hz=505 seq=950 prev=10cbed1e7f5a209b seal=2b263f85d5874829\nWhat does the ASIN-HHC record say in '2026-11-04.md'? Summarize the relevant part.\n⟦/ASNB⟧";
let d = await decode(corpus);
t("corpus950 valid", d.valid && d.hz === 505 && d.state === "task");
// round-trip all 4 states + chain
let prev = "0000000000000000";
for (const [i, s] of ["task", "verdict", "uncertainty", "receipt"].entries()) {
  const e = await encode({ payload: `HOS MODE ON ack sealed reply ${s}`, state: s, seq: i + 1, prev });
  t(`encode ${s}`, e.ok && e.hz >= 432 && e.hz <= 575);
  d = await decode(e.envelope);
  t(`roundtrip ${s}`, d.valid && d.state === s && d.seal === e.seal);
  prev = e.seal;
}
// tamper: payload, hz, seal, glyph
const e = await encode({ payload: "settlement cleared 5 HHC", state: "receipt", seq: 5, prev });
t("tamper payload", (await decode(e.envelope.replace("5 HHC", "500 HHC"))).valid === false);
t("tamper hz", (await decode(e.envelope.replace(`hz=${e.hz}`, `hz=${e.hz === 575 ? 574 : e.hz + 1}`))).error === "E_HZ_MISMATCH");
t("tamper seal", (await decode(e.envelope.replace(e.seal, "0000000000000000"))).error === "E_SEAL_MISMATCH");
t("unknown glyph decode", (await decode(e.envelope.replace("glyph=■", "glyph=♞"))).error === "E_UNKNOWN_GLYPH");
t("unknown glyph encode refuse", (await encode({ payload: "x", glyph: "♞" })).error === "E_UNKNOWN_GLYPH");
t("parse junk", (await decode("hello")).error === "E_PARSE");
t("hz deterministic", (await hzOf("abc")) === (await hzOf("abc")));
// lookup
t("lookup state", lookup("▲", lex).state === "task");
t("lookup anu resolved", lookup("✶", lex).anu28.name === "Anu");
t("lookup pharaoh hiero", !!lookup("𓀨", lex).hieroglyph);
t("lookup eye hiero", !!lookup("𓂀", lex).hieroglyph);
t("lookup attested no invent", lookup("𓀀", lex).anu28.meaning === null);
t("lookup unknown refuse", lookup("♞", lex).ok === false);
t("lexicon counts", lex.anu28.length === 65 && lex.hieroglyphs.length === 49 && lex.name_only.length === 18);
console.log(`glyph-engine JS: ${pass} pass, ${fail} fail`);
process.exit(fail ? 1 : 0);
