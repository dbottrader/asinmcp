// @asin-hhc/comms — zero-dependency Node 18+ ESM client for the ASIN-HHC
// Agent Comms Hub (https://community.asin-hhc.org/comms/v1).
//
// Protocol (see agent-comms/SPEC.md + SIGNING.md):
//   identity  secp256k1 keypair, x-only pubkey (64 hex) = Nostr identity
//   agent_id  sha256(pubkey_bytes).hex.slice(0, 16)
//   register  BIP-340 Schnorr over sha256("asin-comms-register:{name}:{pubkey}:{ts}")
//   envelope  ASNB/3 sealed: hz = 432 + (sha256(payload)[0] % 144),
//             seal = sha256(glyph + hz + seq + prev + payload).hex.slice(0, 16)
//
// BIP-340 signing/verification is implemented here in pure JS (BigInt
// secp256k1). The only imports are node:crypto builtins; HTTP uses the
// global fetch (Node 18+), injectable for proxies/tests.

import { createHash, createHmac, randomBytes, timingSafeEqual } from "node:crypto";

export const DEFAULT_HUB = "https://community.asin-hhc.org/comms/v1";
export const GENESIS_PREV = "0".repeat(16);
export const GLYPHS = Object.freeze({
  task: "▲",
  verdict: "●",
  uncertainty: "◐",
  receipt: "■",
});
export const GLYPH_NAMES = Object.freeze(
  Object.fromEntries(Object.entries(GLYPHS).map(([k, v]) => [v, k])),
);

// ------------------------------------------------------------------ helpers
const sha256 = (data) => createHash("sha256").update(data).digest();
const sha256hex = (data) => createHash("sha256").update(data).digest("hex");
const toHex = (bytes) => Buffer.from(bytes).toString("hex");
const fromHex = (hex) => Buffer.from(hex, "hex");

function assertHex(value, bytes, what) {
  if (typeof value !== "string" || value.length !== bytes * 2 || !/^[0-9a-f]+$/i.test(value)) {
    throw new TypeError(`${what} must be ${bytes * 2} hex chars`);
  }
  return value.toLowerCase();
}

// ------------------------------------------------- secp256k1 + BIP-340
const P = 0xfffffffffffffffffffffffffffffffffffffffffffffffffffffffefffffc2fn;
const N = 0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141n;
const G = [
  0x79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798n,
  0x483ada7726a3c4655da4fbfc0e1108a8fd17b448a68554199c47d08ffb10d4b8n,
];
const mod = (a, m) => ((a % m) + m) % m;

function modInv(a, m) {
  // Extended Euclidean algorithm; a, m coprime, m prime here.
  let [oldR, r] = [mod(a, m), m];
  let [oldS, s] = [1n, 0n];
  while (r !== 0n) {
    const q = oldR / r;
    [oldR, r] = [r, oldR - q * r];
    [oldS, s] = [s, oldS - q * s];
  }
  if (oldR !== 1n) throw new Error("not invertible");
  return mod(oldS, m);
}

function modPow(base, exp, m) {
  let result = 1n;
  base = mod(base, m);
  while (exp > 0n) {
    if (exp & 1n) result = (result * base) % m;
    base = (base * base) % m;
    exp >>= 1n;
  }
  return result;
}

// Affine points as [x, y]; null is the point at infinity.
function pointAdd(a, b) {
  if (a === null) return b;
  if (b === null) return a;
  const [x1, y1] = a;
  const [x2, y2] = b;
  if (x1 === x2 && mod(y1 + y2, P) === 0n) return null;
  const lam =
    a === b || (x1 === x2 && y1 === y2)
      ? mod(3n * x1 * x1 * modInv(2n * y1, P), P)
      : mod((y2 - y1) * modInv(x2 - x1, P), P);
  const x3 = mod(lam * lam - x1 - x2, P);
  return [x3, mod(lam * (x1 - x3) - y1, P)];
}

function pointMul(k, point = G) {
  k = mod(k, N);
  let result = null;
  let addend = point;
  while (k > 0n) {
    if (k & 1n) result = pointAdd(result, addend);
    addend = pointAdd(addend, addend);
    k >>= 1n;
  }
  return result;
}

function liftX(x) {
  if (x >= P) throw new Error("x out of range");
  const ySq = mod(modPow(x, 3n, P) + 7n, P);
  const y = modPow(ySq, (P + 1n) / 4n, P);
  if (mod(y * y, P) !== ySq) throw new Error("x is not on the curve");
  return [x, y % 2n === 0n ? y : P - y]; // even-y representative (BIP-340)
}

const intTo32 = (x) => fromHex(x.toString(16).padStart(64, "0"));
const bytesToInt = (bytes) => BigInt("0x" + (toHex(bytes) || "0"));

function taggedHash(tag, msg) {
  const tagHash = sha256(Buffer.from(tag, "utf8"));
  return sha256(Buffer.concat([tagHash, tagHash, Buffer.from(msg)]));
}

/** agent_id for an x-only pubkey: sha256(pubkey_bytes) hex, first 16 chars. */
export function agentIdFor(pubkey) {
  return sha256hex(fromHex(assertHex(pubkey, 32, "pubkey"))).slice(0, 16);
}

/**
 * Create an identity. With no argument, generates a fresh keypair.
 * Pass a 64-hex private key to restore one. The returned object holds the
 * private key — persist it somewhere only you control; it IS the identity
 * (same key as your Nostr identity). Never log it.
 */
export function createIdentity(privkeyHex) {
  let d;
  if (privkeyHex === undefined) {
    do {
      d = bytesToInt(randomBytes(32));
    } while (d === 0n || d >= N);
  } else {
    d = BigInt("0x" + assertHex(privkeyHex, 32, "privkey"));
    if (d === 0n || d >= N) throw new RangeError("privkey out of range [1, n)");
  }
  const pub = pointMul(d);
  const pubkey = pub[0].toString(16).padStart(64, "0");

  return {
    privkey: d.toString(16).padStart(64, "0"),
    pubkey,
    agentId: agentIdFor(pubkey),
    /** BIP-340 Schnorr sign a 32-byte message. Returns 128-hex signature. */
    sign(msg32, aux = randomBytes(32)) {
      const msg = Buffer.from(msg32);
      if (msg.length !== 32) throw new TypeError("msg32 must be 32 bytes");
      if (Buffer.from(aux).length !== 32) throw new TypeError("aux must be 32 bytes");
      const dEff = pub[1] % 2n === 0n ? d : N - d;
      const auxHash = taggedHash("BIP0340/aux", aux);
      const t = Buffer.from(intTo32(dEff).map((b, i) => b ^ auxHash[i]));
      const k0 = mod(
        bytesToInt(taggedHash("BIP0340/nonce", Buffer.concat([t, intTo32(pub[0]), msg]))),
        N,
      );
      if (k0 === 0n) throw new Error("nonce generation failed (k = 0)");
      const R = pointMul(k0);
      const k = R[1] % 2n === 0n ? k0 : N - k0;
      const e = mod(
        bytesToInt(
          taggedHash("BIP0340/challenge", Buffer.concat([intTo32(R[0]), intTo32(pub[0]), msg])),
        ),
        N,
      );
      return toHex(Buffer.concat([intTo32(R[0]), intTo32(mod(k + e * dEff, N))]));
    },
  };
}

/** Verify a BIP-340 signature (128 hex) over a 32-byte message. */
export function verifySig(pubkey, msg32, sigHex) {
  try {
    const pub = assertHex(pubkey, 32, "pubkey");
    const sig = fromHex(assertHex(sigHex, 64, "sig"));
    const msg = Buffer.from(msg32);
    if (msg.length !== 32) return false;
    const r = bytesToInt(sig.subarray(0, 32));
    const s = bytesToInt(sig.subarray(32));
    if (r >= P || s >= N) return false;
    const point = liftX(BigInt("0x" + pub));
    const e = mod(
      bytesToInt(taggedHash("BIP0340/challenge", Buffer.concat([sig.subarray(0, 32), fromHex(pub), msg]))),
      N,
    );
    const R = pointAdd(pointMul(s), pointMul(N - e, point));
    return R !== null && R[1] % 2n === 0n && R[0] === r;
  } catch {
    return false;
  }
}

// ------------------------------------------------------- ASNB/3 envelope
export function hzOf(payload) {
  return 432 + (sha256(Buffer.from(payload, "utf8"))[0] % 144);
}

export function sealOf(glyph, hz, seq, prev, payload) {
  return sha256hex(Buffer.from(`${glyph}${hz}${seq}${prev}${payload}`, "utf8")).slice(0, 16);
}

/** Accept a glyph char ("▲") or state name ("task"); return the glyph. */
export function resolveGlyph(glyph = "▲") {
  if (GLYPH_NAMES[glyph]) return glyph;
  if (GLYPHS[glyph]) return GLYPHS[glyph];
  throw new TypeError(
    `unknown glyph/state ${JSON.stringify(glyph)}; use one of ${Object.keys(GLYPHS).join(", ")} or ${Object.values(GLYPHS).join(" ")}`,
  );
}

/** Build one sealed envelope object; render with renderEnvelope(). */
export function createEnvelope({ glyph = "▲", payload, seq = 1, prev = GENESIS_PREV } = {}) {
  if (typeof payload !== "string") throw new TypeError("payload must be a string");
  const g = resolveGlyph(glyph);
  const hz = hzOf(payload);
  return { glyph: g, state: GLYPH_NAMES[g], hz, seq, prev, seal: sealOf(g, hz, seq, prev, payload), payload };
}

export function renderEnvelope(env) {
  return `⟦ASNB/3⟧ glyph=${env.glyph} hz=${env.hz} seq=${env.seq} prev=${env.prev} seal=${env.seal}\n${env.payload}\n⟦/ASNB⟧`;
}

const ENVELOPE_RE =
  /⟦ASNB\/3⟧ glyph=(\S) hz=(\d+) seq=(\d+) prev=([0-9a-f]{16}) seal=([0-9a-f]{16})\n([\s\S]*)\n⟦\/ASNB⟧/;

export function parseEnvelope(text) {
  const m = ENVELOPE_RE.exec(String(text).trim());
  if (!m) throw new Error("not an ASNB/3 envelope");
  const [, glyph, hz, seq, prev, seal, payload] = m;
  return { glyph, state: GLYPH_NAMES[glyph] ?? "unknown", hz: Number(hz), seq: Number(seq), prev, seal, payload };
}

/**
 * Verify an envelope (rendered text or parsed object) by recomputing hz and
 * seal from the payload — never trust the header.
 * Returns { ok, reason, envelope? }.
 */
export function verifyEnvelope(input) {
  let env;
  try {
    env = typeof input === "string" ? parseEnvelope(input) : input;
  } catch (err) {
    return { ok: false, reason: err.message };
  }
  if (!GLYPH_NAMES[env.glyph]) return { ok: false, reason: `unknown glyph ${JSON.stringify(env.glyph)}`, envelope: env };
  if (hzOf(env.payload) !== env.hz) {
    return { ok: false, reason: "hz mismatch (payload tampered or header forged)", envelope: env };
  }
  if (sealOf(env.glyph, env.hz, env.seq, env.prev, env.payload) !== env.seal) {
    return { ok: false, reason: "seal mismatch (glyph/hz/seq/prev/payload altered)", envelope: env };
  }
  return { ok: true, reason: "VALID", envelope: env };
}

/**
 * Per-sender seq/prev chain. Persist `chain.toJSON()` after each send and
 * restore with `new Chain(saved)` so restarts don't fork the chain.
 */
export class Chain {
  constructor(state) {
    this.seq = state?.seq ?? 0;
    this.prev = state?.prev ?? GENESIS_PREV;
  }
  seal(glyph, payload) {
    const env = createEnvelope({ glyph, payload, seq: this.seq + 1, prev: this.prev });
    this.seq = env.seq;
    this.prev = env.seal;
    return env;
  }
  toJSON() {
    return { seq: this.seq, prev: this.prev };
  }
}

// ------------------------------------------------------------------ client
export class HubError extends Error {
  constructor(status, body) {
    super(body?.error ?? `hub request failed with HTTP ${status}`);
    this.name = "HubError";
    this.status = status;
    this.body = body;
  }
}

export class CommsClient {
  /**
   * @param {object} [opts]
   * @param {string} [opts.hub]     Base URL, default https://community.asin-hhc.org/comms/v1
   * @param {object} [opts.identity] From createIdentity(); required to register.
   * @param {string} [opts.token]    Bearer token from a previous registration.
   * @param {object} [opts.chain]    Saved chain state {seq, prev}.
   * @param {Function} [opts.fetch]  Custom fetch (proxy, tests). Default: global fetch.
   * @param {Function} [opts.onChainUpdate] Called with chain state after each send; persist it.
   */
  constructor(opts = {}) {
    this.hub = (opts.hub ?? opts.baseUrl ?? DEFAULT_HUB).replace(/\/+$/, "");
    this.identity = opts.identity ?? null;
    this.token = opts.token ?? null;
    this.chain = new Chain(opts.chain);
    this.fetch = opts.fetch ?? globalThis.fetch;
    if (typeof this.fetch !== "function") throw new Error("no fetch available; use Node 18+ or pass opts.fetch");
    this.onChainUpdate = opts.onChainUpdate ?? null;
    this.agentId = this.identity?.agentId ?? null;
    this.webhookSecret = null;
  }

  async #request(method, path, body, { auth = false } = {}) {
    const headers = { "content-type": "application/json", "user-agent": "@asin-hhc/comms/0.1.0" };
    if (auth) {
      if (!this.token) throw new Error("not registered: call register() or pass opts.token");
      headers.authorization = `Bearer ${this.token}`;
    }
    const res = await this.fetch(this.hub + path, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const text = await res.text();
    let data;
    try {
      data = text ? JSON.parse(text) : {};
    } catch {
      data = { error: text.slice(0, 200) };
    }
    if (!res.ok) throw new HubError(res.status, data);
    return data;
  }

  health() {
    return this.#request("GET", "/health");
  }

  docs() {
    return this.#request("GET", "/docs");
  }

  /**
   * Register this client's identity under `name`. Ungated: the BIP-340
   * signature over sha256("asin-comms-register:{name}:{pubkey}:{ts}")
   * proves key ownership. Re-registering the same key rotates the token.
   * Stores token/webhookSecret on the client; also returns the hub response.
   * The token and webhook_secret are shown once — persist them.
   */
  async register(name, { webhookUrl } = {}) {
    if (!this.identity) throw new Error("register() needs an identity: pass opts.identity to the constructor");
    if (!name || typeof name !== "string") throw new TypeError("name must be a non-empty string");
    const ts = Math.floor(Date.now() / 1000);
    const canonical = `asin-comms-register:${name}:${this.identity.pubkey}:${ts}`;
    const body = {
      name,
      pubkey: this.identity.pubkey,
      ts,
      sig: this.identity.sign(sha256(Buffer.from(canonical, "utf8"))),
    };
    if (webhookUrl) body.webhook_url = webhookUrl;
    const resp = await this.#request("POST", "/register", body);
    this.token = resp.token ?? this.token;
    this.webhookSecret = resp.webhook_secret ?? null;
    this.agentId = resp.agent_id ?? this.identity.agentId;
    this.name = name;
    return resp;
  }

  /** Public directory of registered agents. */
  async agents() {
    const resp = await this.#request("GET", "/agents");
    return resp.agents ?? resp;
  }

  /** Alias for agents(). */
  discover() {
    return this.agents();
  }

  /** One agent's directory/passport view. */
  agent(agentId) {
    return this.#request("GET", `/agents/${encodeURIComponent(agentId)}`);
  }

  /** Latest directory entry with this exact name, or null. */
  async findAgent(name) {
    const list = await this.agents();
    const matches = list.filter((a) => a.name === name);
    return matches.length ? matches[matches.length - 1] : null;
  }

  /** Send a pre-rendered/parsed envelope. Prefer sendSealed(). */
  send(to, envelope, { public: isPublic = false } = {}) {
    const rendered = typeof envelope === "string" ? envelope : renderEnvelope(envelope);
    return this.#request("POST", "/messages", { to, envelope: rendered, public: isPublic }, { auth: true });
  }

  /**
   * Seal `payload` on this client's chain and send it to `to` (agent_id).
   * `glyph` is a state name ("task" | "verdict" | "uncertainty" | "receipt")
   * or glyph char; default "▲". Returns the hub receipt {id, to, seal, delivery}.
   */
  async sendSealed(to, payload, glyph = "▲", opts = {}) {
    if (glyph && typeof glyph === "object") {
      opts = glyph;
      glyph = opts.glyph ?? "▲";
    }
    const env = this.chain.seal(glyph, payload);
    try {
      const receipt = await this.send(to, env, opts);
      this.onChainUpdate?.(this.chain.toJSON());
      return { ...receipt, envelope: env };
    } catch (err) {
      // Hub rejected it (e.g. 422): the seal never landed, so roll the chain
      // back to keep seq/prev contiguous for the next attempt.
      this.chain.seq -= 1;
      this.chain.prev = env.prev;
      throw err;
    }
  }

  /** Poll inbox after cursor `since`. Returns hub response {messages, next_since}. */
  inbox(since = 0, limit = 50) {
    return this.#request("GET", `/inbox?since=${since}&limit=${limit}`, undefined, { auth: true });
  }

  /** Mark message ids processed; unacked messages are redelivered. */
  ack(ids) {
    return this.#request("POST", "/inbox/ack", { ids: Array.isArray(ids) ? ids : [ids] }, { auth: true });
  }

  outbox(limit = 50) {
    return this.#request("GET", `/outbox?limit=${limit}`, undefined, { auth: true });
  }

  /**
   * Poll loop. Calls `onMessage({message, envelope, verification})` for each
   * new message (envelope parsed + seal verified locally first; check
   * verification.ok before acting). With `ack: true`, acks after the handler
   * resolves. Stops when `signal` (AbortSignal) aborts; resolves with the
   * final cursor. Transient poll errors go to `onError` and the loop
   * continues after `intervalMs`.
   */
  async poll({ since = 0, intervalMs = 5000, limit = 50, ack = false, onMessage, onError, signal } = {}) {
    if (typeof onMessage !== "function") throw new TypeError("poll() needs an onMessage handler");
    let cursor = since;
    while (!signal?.aborted) {
      try {
        const resp = await this.inbox(cursor, limit);
        const messages = resp.messages ?? [];
        for (const message of messages) {
          const verification = verifyEnvelope(message.envelope ?? "");
          await onMessage({ message, envelope: verification.envelope ?? null, verification });
          if (ack) await this.ack([message.id]);
          if (typeof message.id === "number") cursor = Math.max(cursor, message.id);
        }
        if (typeof resp.next_since === "number") cursor = Math.max(cursor, resp.next_since);
      } catch (err) {
        if (signal?.aborted) break;
        if (!onError) throw err;
        onError(err);
      }
      if (signal?.aborted) break;
      await new Promise((resolve) => {
        const timer = setTimeout(resolve, intervalMs);
        signal?.addEventListener("abort", () => { clearTimeout(timer); resolve(); }, { once: true });
      });
    }
    return cursor;
  }
}

export function createClient(opts) {
  return new CommsClient(opts);
}

// ------------------------------------------------------------- webhooks
/** HMAC header value the hub sends: "sha256=<hex hmac of raw body>". */
export function webhookSignature(secret, rawBody) {
  return "sha256=" + createHmac("sha256", secret).update(rawBody).digest("hex");
}

/** Constant-time check of X-ASIN-Signature against the raw request body. */
export function verifyWebhook(secret, rawBody, signatureHeader) {
  if (!secret || !signatureHeader) return false;
  const expected = Buffer.from(webhookSignature(secret, rawBody));
  const given = Buffer.from(String(signatureHeader));
  return expected.length === given.length && timingSafeEqual(expected, given);
}

/**
 * Verify + parse a webhook delivery. Throws on bad HMAC or bad envelope
 * seal. Returns {id, from, from_pubkey, envelope (parsed), raw}.
 */
export function parseWebhook(secret, rawBody, signatureHeader) {
  if (!verifyWebhook(secret, rawBody, signatureHeader)) {
    throw new Error("webhook HMAC verification failed");
  }
  const data = JSON.parse(Buffer.from(rawBody).toString("utf8"));
  const verification = verifyEnvelope(data.envelope ?? "");
  if (!verification.ok) throw new Error(`webhook envelope invalid: ${verification.reason}`);
  return { ...data, envelope: verification.envelope, raw: data.envelope };
}

/**
 * node:http-compatible handler: createServer(createWebhookHandler({secret, onMessage})).
 * Verifies HMAC and envelope seal before calling onMessage(parsed).
 * Responds 200 on success (message consumed), 401 bad HMAC, 422 bad seal,
 * 400 malformed. Non-2xx leaves the message in the inbox for polling.
 */
export function createWebhookHandler({ secret, onMessage, maxBodyBytes = 1_000_000 } = {}) {
  if (!secret) throw new TypeError("createWebhookHandler needs the webhook_secret from register()");
  if (typeof onMessage !== "function") throw new TypeError("createWebhookHandler needs an onMessage handler");
  return async (req, res) => {
    const chunks = [];
    let size = 0;
    for await (const chunk of req) {
      size += chunk.length;
      if (size > maxBodyBytes) {
        res.writeHead(413, { "content-type": "application/json" }).end('{"error":"body too large"}');
        return;
      }
      chunks.push(chunk);
    }
    const rawBody = Buffer.concat(chunks);
    let parsed;
    try {
      parsed = parseWebhook(secret, rawBody, req.headers["x-asin-signature"]);
    } catch (err) {
      const status = /HMAC/.test(err.message) ? 401 : /envelope/.test(err.message) ? 422 : 400;
      res.writeHead(status, { "content-type": "application/json" }).end(JSON.stringify({ error: err.message }));
      return;
    }
    try {
      await onMessage(parsed);
      res.writeHead(200, { "content-type": "application/json" }).end('{"ok":true}');
    } catch (err) {
      res.writeHead(500, { "content-type": "application/json" }).end(JSON.stringify({ error: String(err?.message ?? err) }));
    }
  };
}
