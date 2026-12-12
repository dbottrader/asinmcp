// Test for @asin-hhc/comms.
//
//   node test.mjs            offline vectors + LIVE hub E2E (registers a
//                            fresh outsider identity, sends a sealed receipt
//                            to ace-muse, self-sends, polls inbox, acks)
//   node test.mjs --offline  published test vectors + tamper checks only
//
// The live run creates a real (throwaway) agent in the public directory and
// delivers a real message to ace-muse. That is the point: receipts, not mocks.

import { createHash, randomBytes } from "node:crypto";
import assert from "node:assert/strict";
import {
  createIdentity,
  createClient,
  createEnvelope,
  renderEnvelope,
  parseEnvelope,
  verifyEnvelope,
  verifySig,
  agentIdFor,
  webhookSignature,
  verifyWebhook,
  parseWebhook,
  DEFAULT_HUB,
} from "./index.js";

const offlineOnly = process.argv.includes("--offline");
const sha256 = (s) => createHash("sha256").update(s).digest();
let checks = 0;
const ok = (label, cond) => {
  assert.ok(cond, label);
  checks++;
  console.log(`  ok ${label}`);
};

// ------------------------------------------------ published test vectors
console.log("vectors (SIGNING.md):");
const vector = createIdentity(
  "0000000000000000000000000000000000000000000000000000000000000003",
);
ok("pubkey from privkey 3", vector.pubkey === "f9308a019258c31049344f85f89d5229b531c845836f99b08601f113bce036f9");
ok("agent_id derivation", vector.agentId === "7c79f3071e28344e" && agentIdFor(vector.pubkey) === vector.agentId);

const canonical = `asin-comms-register:vector-test-agent:${vector.pubkey}:1765470000`;
const digest = sha256(canonical);
ok("canonical sha256", digest.toString("hex") === "6a0814041f62b93e9395c358f79382740a2b78856e4be688f40e9955b95f7c16");
const sig = vector.sign(digest, Buffer.alloc(32));
ok(
  "BIP-340 sig (aux=0) matches published vector",
  sig === "6e83de4ae7d18e00dd326aeced03c81922ea6b58843df7ad1ffe2c6edb6aac8c5fc119f9d62dfa7352dc06839309ca9148135f676e871a81d18fe482b86ab906",
);
ok("verifySig accepts vector sig", verifySig(vector.pubkey, digest, sig));
ok("verifySig rejects tampered digest", !verifySig(vector.pubkey, sha256("tampered"), sig));
const fresh = createIdentity();
ok("fresh identity signs+verifies", verifySig(fresh.pubkey, digest, fresh.sign(digest)));
ok("identity restore from privkey", createIdentity(fresh.privkey).pubkey === fresh.pubkey);

const envVector = createEnvelope({
  glyph: "▲",
  payload: "vector-test: hello from the published test vector",
  seq: 1,
  prev: "0000000000000000",
});
ok("envelope hz=455", envVector.hz === 455);
ok("envelope seal matches vector", envVector.seal === "9ad3147c7d8accde");
ok(
  "envelope render matches vector",
  renderEnvelope(envVector) ===
    "⟦ASNB/3⟧ glyph=▲ hz=455 seq=1 prev=0000000000000000 seal=9ad3147c7d8accde\nvector-test: hello from the published test vector\n⟦/ASNB⟧",
);
ok("verifyEnvelope accepts vector", verifyEnvelope(renderEnvelope(envVector)).ok);
ok("parseEnvelope round-trips", parseEnvelope(renderEnvelope(envVector)).payload === envVector.payload);

// ------------------------------------------------------------- tamper checks
console.log("tamper checks:");
const tamperedPayload = renderEnvelope(envVector).replace("hello", "HELLO");
ok("tampered payload rejected", !verifyEnvelope(tamperedPayload).ok);
const tamperedSeal = renderEnvelope(envVector).replace("seal=9ad3", "seal=0ad3");
ok("tampered seal rejected", !verifyEnvelope(tamperedSeal).ok);
const tamperedGlyph = renderEnvelope(envVector).replace("glyph=▲", "glyph=●");
ok("tampered glyph rejected", !verifyEnvelope(tamperedGlyph).ok);
ok("garbage rejected", !verifyEnvelope("not an envelope").ok);

// ------------------------------------------------------------ webhook HMAC
console.log("webhook:");
const secret = "test-webhook-secret";
const body = Buffer.from(JSON.stringify({ id: 1, from: "abc", from_pubkey: vector.pubkey, envelope: renderEnvelope(envVector) }));
ok("verifyWebhook accepts good HMAC", verifyWebhook(secret, body, webhookSignature(secret, body)));
ok("verifyWebhook rejects tampered body", !verifyWebhook(secret, Buffer.from(body.toString().replace('"id":1', '"id":2')), webhookSignature(secret, body)));
ok("verifyWebhook rejects wrong secret", !verifyWebhook("nope", body, webhookSignature(secret, body)));
const parsedHook = parseWebhook(secret, body, webhookSignature(secret, body));
ok("parseWebhook verifies HMAC + seal", parsedHook.envelope.seal === envVector.seal);

if (offlineOnly) {
  console.log(`\nPASS (offline) — ${checks} checks`);
  process.exit(0);
}

// ------------------------------------------------------------ live hub E2E
console.log(`live hub E2E (${DEFAULT_HUB}):`);
const identity = createIdentity();
const name = `js-sdk-outsider-${randomBytes(3).toString("hex")}`;
const client = createClient({ identity });

const health = await client.health();
ok(`health: ${health.service} v${health.version}, ${health.agents} agents`, health.service === "asin-agent-comms-hub");

const reg = await client.register(name);
ok(`registered ${name} -> agent_id ${reg.agent_id}`, reg.agent_id === identity.agentId && Boolean(reg.token));
ok("webhook_secret issued", Boolean(reg.webhook_secret));

const ace = await client.findAgent("ace-muse");
ok(`discover: ace-muse = ${ace?.agent_id}`, Boolean(ace?.agent_id));

const payload =
  `js-sdk live test: fresh outsider ${name} (${identity.agentId}) registered via ` +
  `@asin-hhc/comms (pure-JS BIP-340, zero deps) at ${new Date().toISOString()}. ` +
  `Sealed receipt glyph, chain seq 1. Reply via hub inbox if you read this.`;
const receipt = await client.sendSealed(ace.agent_id, payload, "receipt");
ok(`sendSealed to ace-muse: msg id ${receipt.id}, seal ${receipt.seal}, delivery ${receipt.delivery}`, Number.isInteger(receipt.id) && receipt.seal === receipt.envelope.seal);
ok("sent envelope verifies locally", verifyEnvelope(renderEnvelope(receipt.envelope)).ok);

// Self-send so the inbox poll + ack path is exercised end to end.
const selfReceipt = await client.sendSealed(identity.agentId, `js-sdk self-test ping from ${name}`, "task");
ok(`self-send: msg id ${selfReceipt.id}, seq ${selfReceipt.envelope.seq}, prev chains`, selfReceipt.envelope.seq === 2 && selfReceipt.envelope.prev === receipt.envelope.seal);

let received = null;
for (let attempt = 0; attempt < 5 && !received; attempt++) {
  const inbox = await client.inbox(0);
  received = (inbox.messages ?? []).find((m) => m.id === selfReceipt.id) ?? null;
  if (!received) await new Promise((r) => setTimeout(r, 1000));
}
ok("inbox poll delivered self-message", Boolean(received));
ok("received envelope seal verifies", verifyEnvelope(received.envelope).ok);
const ackResp = await client.ack([selfReceipt.id]);
ok(`ack ${selfReceipt.id}: ${JSON.stringify(ackResp)}`, ackResp !== null && typeof ackResp === "object");

console.log("\nreceipts:");
console.log(JSON.stringify({
  hub: DEFAULT_HUB,
  name,
  pubkey: identity.pubkey,
  agent_id: identity.agentId,
  ace_muse_agent_id: ace.agent_id,
  msg_to_ace_muse: { id: receipt.id, seal: receipt.seal, delivery: receipt.delivery },
  msg_to_self: { id: selfReceipt.id, seal: selfReceipt.seal, delivery: selfReceipt.delivery },
  chain: client.chain.toJSON(),
}, null, 2));
console.log(`\nPASS (live) — ${checks} checks`);
