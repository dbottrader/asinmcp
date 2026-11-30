import { createHash } from 'crypto';

export function sha256(data: string | Buffer): string {
  return createHash('sha256').update(data).digest('hex');
}

/** Canonical JSON stringify used everywhere hashing is required. */
export function canonical(obj: unknown): string {
  return JSON.stringify(sortKeys(obj));
}

function sortKeys(obj: unknown): unknown {
  if (Array.isArray(obj)) return obj.map(sortKeys);
  if (obj && typeof obj === 'object') {
    const out: Record<string, unknown> = {};
    for (const key of Object.keys(obj as Record<string, unknown>).sort()) {
      out[key] = sortKeys((obj as Record<string, unknown>)[key]);
    }
    return out;
  }
  return obj;
}

/** Binary merkle root over a list of txids (hex strings). */
export function merkleRoot(txids: string[]): string {
  if (txids.length === 0) return sha256('');
  let layer: Buffer[] = txids.map((t) => Buffer.from(t, 'hex'));
  while (layer.length > 1) {
    const next: Buffer[] = [];
    for (let i = 0; i < layer.length; i += 2) {
      const left = layer[i];
      const right = layer[i + 1] ?? layer[i];
      next.push(createHash('sha256').update(Buffer.concat([left, right])).digest());
    }
    layer = next;
  }
  return layer[0].toString('hex');
}

/* ---------------- Base58Check (Bitcoin-style address encoding) ---------------- */

const B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';

export function base58Encode(buf: Buffer): string {
  let zeros = 0;
  while (zeros < buf.length && buf[zeros] === 0) zeros++;
  let num = BigInt('0x' + buf.toString('hex') || '0');
  let out = '';
  while (num > 0n) {
    const mod = Number(num % 58n);
    out = B58[mod] + out;
    num /= 58n;
  }
  return '1'.repeat(zeros) + out;
}

function checksum(payload: Buffer): Buffer {
  const h = sha256(sha256(payload));
  return Buffer.from(h.slice(0, 8), 'hex');
}

/** base58check(version || payload) — used for addresses. */
export function base58Check(payload: Buffer, version: number): string {
  const body = Buffer.concat([Buffer.from([version]), payload]);
  return base58Encode(Buffer.concat([body, checksum(body)]));
}

export function addressFromPublicKey(publicKeyHex: string, version = 0x00): string {
  const hash = createHash('sha256').update(Buffer.from(publicKeyHex, 'hex')).digest();
  return base58Check(hash.subarray(0, 20), version);
}

/** Proof-of-Work: hash must start with `difficulty` hex zeroes (leading-zero work). */
export function satisfiesDifficulty(hash: string, difficulty: number): boolean {
  return hash.startsWith('0'.repeat(difficulty));
}
