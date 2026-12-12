export const E2EE_DOMAIN: string;
export class E2EEError extends Error { status: number; }
export interface E2EEIdentity {
  seedHex: string; pubkey: string; x25519Pubkey: string; fingerprint: string;
}
export interface E2EEEnvelope {
  header: Record<string, unknown>; ciphertext: string; signature: string;
}
export function canonicalJson(obj: unknown): string;
export function ed25519PrivToX25519(seed: string | Buffer): Buffer;
export function ed25519PubToX25519(edPub: string | Buffer): Buffer;
export function x25519Public(scalar: Buffer): Buffer;
export function hkdfSha256(ikm: Buffer, salt: Buffer, info: Buffer, length?: number): Buffer;
export function createE2EEIdentity(seedHex?: string): E2EEIdentity;
export function e2eeEncrypt(
  plaintext: string | Buffer,
  opts: {
    sender: E2EEIdentity; senderId: string; recipientId: string;
    recipientPubkey: string; mode?: "ephemeral" | "static";
    harmonicConstant?: number; seq?: number;
  },
): E2EEEnvelope;
export function e2eeDecrypt(
  envelope: E2EEEnvelope,
  opts: {
    recipient: E2EEIdentity; expectedSenderPubkey?: string;
    maxAgeSeconds?: number | null;
  },
): Buffer;
