// @asin-hhc/comms/e2ee — ASIN-HHC E2EE v1, Node 18+ builtins only.
// Ed25519 identity -> X25519 ECDH (birational conversion) + HKDF-SHA256 +
// ChaCha20-Poly1305 AEAD, header bound as AAD, Ed25519 signature over
// header.ciphertext. Byte-compatible with asin_hhc_comms.e2ee (Python).
//
// Modes: "ephemeral" (default; fresh X25519 ephemeral per message, sender-
// compromise does not decrypt past messages) and "static" (converted-static
// to converted-static; no forward secrecy — compatibility only).
// Recipient static-key compromise decrypts past messages in both modes
// (no ratchet/prekeys yet). Hub identity is secp256k1, NOT Ed25519: bind
// this Ed25519 pubkey to a hub agent via a signed directory entry / TOFU
// fingerprint or a relay can MITM by swapping keys. The 428 harmonic
// constant is an HKDF domain-separation label, not entropy.

import {
  createCipheriv, createDecipheriv, createHash, createHmac,
  createPrivateKey, createPublicKey, diffieHellman, generateKeyPairSync,
  randomBytes, sign as cryptoSign, verify as cryptoVerify,
} from "node:crypto";

export const E2EE_DOMAIN = "ASIN-HHC-E2EE-v1";
const P = (1n << 255n) - 19n;

// DER prefixes for raw 32-byte keys (SPKI / PKCS8).
const SPKI = { ed25519: "302a300506032b6570032100", x25519: "302a300506032b656e032100" };
const PKCS8 = { ed25519: "302e020100300506032b657004220420", x25519: "302e020100300506032b656e04220420" };

export class E2EEError extends Error {
  constructor(msg) { super(msg); this.name = "E2EEError"; this.status = 422; }
}

const toHex = (b) => Buffer.from(b).toString("hex");
function hex32(value, what) {
  if (typeof value !== "string" || !/^[0-9a-f]{64}$/i.test(value)) {
    throw new E2EEError(`${what} must be 64 hex chars`);
  }
  return Buffer.from(value, "hex");
}
const rawPub = (keyObj) => keyObj.export({ type: "spki", format: "der" }).subarray(-32);
const pubKeyObj = (kind, raw) =>
  createPublicKey({ key: Buffer.concat([Buffer.from(SPKI[kind], "hex"), raw]), format: "der", type: "spki" });
const privKeyObj = (kind, raw) =>
  createPrivateKey({ key: Buffer.concat([Buffer.from(PKCS8[kind], "hex"), raw]), format: "der", type: "pkcs8" });

export function canonicalJson(obj) {
  if (obj === null || typeof obj !== "object") return JSON.stringify(obj);
  if (Array.isArray(obj)) return "[" + obj.map(canonicalJson).join(",") + "]";
  return "{" + Object.keys(obj).sort()
    .map((k) => JSON.stringify(k) + ":" + canonicalJson(obj[k])).join(",") + "}";
}

// ------------------------------------------------------- Ed25519 <-> X25519
export function ed25519PrivToX25519(seed) {
  const raw = Buffer.isBuffer(seed) ? seed : hex32(seed, "ed25519 seed");
  if (raw.length !== 32) throw new E2EEError("ed25519 seed must be 32 bytes");
  const h = Buffer.from(createHash("sha512").update(raw).digest().subarray(0, 32));
  h[0] &= 248; h[31] &= 127; h[31] |= 64;
  return h;
}

function modPow(base, exp, m) {
  let r = 1n; base %= m;
  while (exp > 0n) { if (exp & 1n) r = (r * base) % m; base = (base * base) % m; exp >>= 1n; }
  return r;
}

export function ed25519PubToX25519(edPub) {
  const raw = Buffer.from(Buffer.isBuffer(edPub) ? edPub : hex32(edPub, "ed25519 pubkey"));
  if (raw.length !== 32) throw new E2EEError("ed25519 pubkey must be 32 bytes");
  raw[31] &= 0x7f;
  // little-endian y -> BigInt
  let y = 0n;
  for (let i = 31; i >= 0; i--) y = (y << 8n) | BigInt(raw[i]);
  if (y >= P) throw new E2EEError("ed25519 pubkey y out of range (non-canonical)");
  if (y === 1n) throw new E2EEError("ed25519 pubkey y=1 has no Montgomery image");
  const u = (((1n + y) % P) * modPow((1n - y + P) % P, P - 2n, P)) % P;
  if (u === 0n) throw new E2EEError("converted x25519 pubkey is small-order");
  const out = Buffer.alloc(32);
  let v = u;
  for (let i = 0; i < 32; i++) { out[i] = Number(v & 0xffn); v >>= 8n; }
  return out;
}

export function x25519Public(scalar) {
  return rawPub(createPublicKey(privKeyObj("x25519", scalar)));
}

function x25519Shared(privRaw, pubRaw) {
  let shared;
  try {
    shared = diffieHellman({
      privateKey: privKeyObj("x25519", privRaw),
      publicKey: pubKeyObj("x25519", pubRaw),
    });
  } catch (e) {
    throw new E2EEError(`x25519 failed (small-order peer key?): ${e.message}`);
  }
  if (shared.every((b) => b === 0)) {
    throw new E2EEError("x25519 all-zero shared secret (small-order peer key)");
  }
  return shared;
}

export function hkdfSha256(ikm, salt, info, length = 32) {
  const prk = createHmac("sha256", salt?.length ? salt : Buffer.alloc(32)).update(ikm).digest();
  const out = []; let t = Buffer.alloc(0); let counter = 1; let total = 0;
  while (total < length) {
    t = createHmac("sha256", prk).update(Buffer.concat([t, info, Buffer.from([counter++])])).digest();
    out.push(t); total += t.length;
  }
  return Buffer.concat(out).subarray(0, length);
}

// ---------------------------------------------------------------- identity
export function createE2EEIdentity(seedHex) {
  const seed = seedHex === undefined ? randomBytes(32) : hex32(seedHex, "ed25519 seed");
  const priv = privKeyObj("ed25519", seed);
  const pubkey = toHex(rawPub(createPublicKey(priv)));
  return {
    seedHex: toHex(seed),
    pubkey,
    x25519Pubkey: toHex(ed25519PubToX25519(Buffer.from(pubkey, "hex"))),
    fingerprint: createHash("sha256").update(Buffer.from(pubkey, "hex")).digest("hex").slice(0, 32),
  };
}

// ---------------------------------------------------------------- envelope
function sessionKey(shared, senderId, recipientId, mode, harmonic, salt) {
  return hkdfSha256(shared, salt,
    Buffer.from(`${E2EE_DOMAIN}|${mode}|${senderId}|${recipientId}|${harmonic}`, "utf8"), 32);
}

export function e2eeEncrypt(plaintext, {
  sender, senderId, recipientId, recipientPubkey,
  mode = "ephemeral", harmonicConstant = 428, seq = 1,
  _ephemeralPriv, _nonce, _timestamp,
} = {}) {
  if (!["ephemeral", "static"].includes(mode)) throw new E2EEError("mode must be 'ephemeral' or 'static'");
  const pt = Buffer.isBuffer(plaintext) ? plaintext : Buffer.from(String(plaintext), "utf8");
  const recipientXPub = ed25519PubToX25519(hex32(recipientPubkey, "recipient pubkey"));
  let ephemeralPub = null, shared, salt;
  if (mode === "ephemeral") {
    const ephPriv = _ephemeralPriv ? Buffer.from(_ephemeralPriv, "hex") : randomBytes(32);
    ephemeralPub = x25519Public(ephPriv);
    shared = x25519Shared(ephPriv, recipientXPub);
    salt = Buffer.concat([ephemeralPub, recipientXPub]);
  } else {
    shared = x25519Shared(ed25519PrivToX25519(sender.seedHex), recipientXPub);
    salt = Buffer.concat([Buffer.from(sender.x25519Pubkey, "hex"), recipientXPub]);
  }
  const nonce = _nonce ? Buffer.from(_nonce, "hex") : randomBytes(12);
  if (nonce.length !== 12) throw new E2EEError("nonce must be 12 bytes");
  const header = {
    v: 1,
    alg: "X25519-ECDH+HKDF-SHA256+ChaCha20-Poly1305+Ed25519",
    mode, from: senderId, to: recipientId,
    sender_pubkey: sender.pubkey,
    recipient_pubkey: recipientPubkey.toLowerCase(),
    ephemeral_pubkey: ephemeralPub ? toHex(ephemeralPub) : null,
    nonce: toHex(nonce),
    harmonic_constant: harmonicConstant,
    seq,
    timestamp: _timestamp ?? Math.floor(Date.now() / 1000),
  };
  const aad = Buffer.from(canonicalJson(header), "utf8");
  const key = sessionKey(shared, senderId, recipientId, mode, harmonicConstant, salt);
  const cipher = createCipheriv("chacha20-poly1305", key, nonce, { authTagLength: 16 });
  cipher.setAAD(aad);
  const ct = Buffer.concat([cipher.update(pt), cipher.final(), cipher.getAuthTag()]);
  const ciphertext = ct.toString("base64");
  const signature = toHex(cryptoSign(null,
    Buffer.concat([aad, Buffer.from("." + ciphertext, "utf8")]),
    privKeyObj("ed25519", hex32(sender.seedHex, "ed25519 seed"))));
  return { header, ciphertext, signature };
}

export function e2eeDecrypt(envelope, {
  recipient, expectedSenderPubkey, maxAgeSeconds = 300, _now,
} = {}) {
  const header = envelope?.header;
  if (!header || typeof envelope.ciphertext !== "string" || typeof envelope.signature !== "string") {
    throw new E2EEError("malformed envelope");
  }
  if (header.v !== 1 || !["ephemeral", "static"].includes(header.mode)) {
    throw new E2EEError("unsupported envelope version/mode");
  }
  if (header.recipient_pubkey !== recipient.pubkey) {
    throw new E2EEError("envelope not addressed to this recipient key");
  }
  const senderPub = String(header.sender_pubkey ?? "").toLowerCase();
  if (expectedSenderPubkey && senderPub !== expectedSenderPubkey.toLowerCase()) {
    throw new E2EEError("sender pubkey does not match pinned key");
  }
  if (maxAgeSeconds !== null) {
    const now = _now ?? Math.floor(Date.now() / 1000);
    if (Math.abs(now - Number(header.timestamp ?? 0)) > maxAgeSeconds) {
      throw new E2EEError("envelope timestamp outside accepted window (replay?)");
    }
  }
  const aad = Buffer.from(canonicalJson(header), "utf8");
  const sigOk = /^[0-9a-f]{128}$/i.test(envelope.signature) && cryptoVerify(null,
    Buffer.concat([aad, Buffer.from("." + envelope.ciphertext, "utf8")]),
    pubKeyObj("ed25519", hex32(senderPub, "sender pubkey")),
    Buffer.from(envelope.signature, "hex"));
  if (!sigOk) throw new E2EEError("Ed25519 signature verification failed (422)");
  const recipientXPriv = ed25519PrivToX25519(recipient.seedHex);
  const recipientXPub = Buffer.from(recipient.x25519Pubkey, "hex");
  let shared, salt;
  if (header.mode === "ephemeral") {
    const ephPub = hex32(header.ephemeral_pubkey ?? "", "ephemeral pubkey");
    shared = x25519Shared(recipientXPriv, ephPub);
    salt = Buffer.concat([ephPub, recipientXPub]);
  } else {
    const senderXPub = ed25519PubToX25519(hex32(senderPub, "sender pubkey"));
    shared = x25519Shared(recipientXPriv, senderXPub);
    salt = Buffer.concat([senderXPub, recipientXPub]);
  }
  const nonce = Buffer.from(String(header.nonce ?? ""), "hex");
  if (nonce.length !== 12) throw new E2EEError("nonce must be 12 bytes");
  const key = sessionKey(shared, header.from, header.to, header.mode,
    header.harmonic_constant ?? 428, salt);
  const ctAndTag = Buffer.from(envelope.ciphertext, "base64");
  if (ctAndTag.length < 16) throw new E2EEError("ciphertext too short");
  const decipher = createDecipheriv("chacha20-poly1305", key, nonce, { authTagLength: 16 });
  decipher.setAAD(aad);
  decipher.setAuthTag(ctAndTag.subarray(-16));
  try {
    return Buffer.concat([decipher.update(ctAndTag.subarray(0, -16)), decipher.final()]);
  } catch {
    throw new E2EEError("AEAD authentication failed (422)");
  }
}
