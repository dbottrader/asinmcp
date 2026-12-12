// E2EE v1 tests: roundtrip, tamper, cross-language vector (shared with
// py/tests/test_e2ee.py — both implementations must reproduce it exactly).
import assert from "node:assert";
import {
  createE2EEIdentity, e2eeDecrypt, e2eeEncrypt, E2EEError,
  ed25519PubToX25519, ed25519PrivToX25519, x25519Public,
} from "./e2ee.js";

const alice = createE2EEIdentity("11".repeat(32));
const bob = createE2EEIdentity("22".repeat(32));
assert.equal(alice.pubkey, "d04ab232742bb4ab3a1368bd4615e4e6d0224ab71a016baf8520a332c9778737");
assert.equal(bob.pubkey, "a09aa5f47a6759802ff955f8dc2d2a14a5c99d23be97f864127ff9383455a4f0");

// Conversion: X25519 pub of converted priv == converted Ed25519 pub.
assert.equal(
  Buffer.from(x25519Public(ed25519PrivToX25519(alice.seedHex))).toString("hex"),
  alice.x25519Pubkey);

for (const mode of ["ephemeral", "static"]) {
  const env = e2eeEncrypt("hello lattice", {
    sender: alice, senderId: "alice", recipientId: "bob",
    recipientPubkey: bob.pubkey, mode,
  });
  assert.equal(
    e2eeDecrypt(env, { recipient: bob, expectedSenderPubkey: alice.pubkey }).toString(),
    "hello lattice");
  const bad = structuredClone(env);
  const raw = Buffer.from(bad.ciphertext, "base64"); raw[0] ^= 1;
  bad.ciphertext = raw.toString("base64");
  assert.throws(() => e2eeDecrypt(bad, { recipient: bob }), E2EEError);
  const bad2 = structuredClone(env); bad2.header.to = "mallory";
  assert.throws(() => e2eeDecrypt(bad2, { recipient: bob }), E2EEError);
  assert.throws(() => e2eeDecrypt(env, { recipient: alice }), E2EEError);
  assert.throws(
    () => e2eeDecrypt(env, { recipient: bob, expectedSenderPubkey: bob.pubkey }),
    E2EEError);
}

// Deterministic cross-language vector.
const VECTOR = {
  header: {
    v: 1, alg: "X25519-ECDH+HKDF-SHA256+ChaCha20-Poly1305+Ed25519",
    mode: "ephemeral", from: "alice", to: "bob",
    sender_pubkey: "d04ab232742bb4ab3a1368bd4615e4e6d0224ab71a016baf8520a332c9778737",
    recipient_pubkey: "a09aa5f47a6759802ff955f8dc2d2a14a5c99d23be97f864127ff9383455a4f0",
    ephemeral_pubkey: "7b0d47d93427f8311160781c7c733fd89f88970aef490d8aa0ee19a4cb8a1b14",
    nonce: "040404040404040404040404", harmonic_constant: 428,
    seq: 7, timestamp: 1765512000,
  },
  ciphertext: "vnDIIsv7Y39Zti7jT1nIMSdD9kqs20I534eAJG4=",
  signature: "65a39c6137c6e88384b0285017175f17d18420d9d699f662f1784a6a9cce2e4c532588e89a86818cee8c54cebbad685efdadb259b0d78d20206790bd6a04e302",
};
const env = e2eeEncrypt("hello lattice", {
  sender: alice, senderId: "alice", recipientId: "bob",
  recipientPubkey: bob.pubkey, mode: "ephemeral", seq: 7,
  _ephemeralPriv: "33".repeat(32), _nonce: "04".repeat(12),
  _timestamp: 1765512000,
});
assert.deepEqual(env, VECTOR);
assert.equal(
  e2eeDecrypt(VECTOR, { recipient: bob, _now: 1765512000 }).toString(),
  "hello lattice");
assert.throws(
  () => e2eeDecrypt(VECTOR, { recipient: bob, _now: 1765512000 + 301 }),
  E2EEError);

console.log("ALL PASS e2ee js");
