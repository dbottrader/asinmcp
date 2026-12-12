export const DEFAULT_HUB: string;
export const GENESIS_PREV: string;
export const GLYPHS: Readonly<{ task: "▲"; verdict: "●"; uncertainty: "◐"; receipt: "■" }>;
export const GLYPH_NAMES: Readonly<Record<string, string>>;

export type Glyph = "▲" | "●" | "◐" | "■";
export type StateName = "task" | "verdict" | "uncertainty" | "receipt";

export interface Identity {
  privkey: string;
  pubkey: string;
  agentId: string;
  sign(msg32: Uint8Array, aux?: Uint8Array): string;
}
export function createIdentity(privkeyHex?: string): Identity;
export function verifySig(pubkey: string, msg32: Uint8Array, sigHex: string): boolean;
export function agentIdFor(pubkey: string): string;

export interface Envelope {
  glyph: Glyph;
  state: string;
  hz: number;
  seq: number;
  prev: string;
  seal: string;
  payload: string;
}
export function hzOf(payload: string): number;
export function sealOf(glyph: string, hz: number, seq: number, prev: string, payload: string): string;
export function resolveGlyph(glyph?: Glyph | StateName): Glyph;
export function createEnvelope(opts: {
  glyph?: Glyph | StateName;
  payload: string;
  seq?: number;
  prev?: string;
}): Envelope;
export function renderEnvelope(env: Envelope): string;
export function parseEnvelope(text: string): Envelope;
export function verifyEnvelope(input: string | Envelope): {
  ok: boolean;
  reason: string;
  envelope?: Envelope;
};

export class Chain {
  constructor(state?: { seq: number; prev: string });
  seq: number;
  prev: string;
  seal(glyph: Glyph | StateName, payload: string): Envelope;
  toJSON(): { seq: number; prev: string };
}

export class HubError extends Error {
  status: number;
  body: any;
}

export interface AgentInfo {
  agent_id: string;
  name: string;
  pubkey: string;
  created?: number;
  [key: string]: any;
}
export interface RegisterResponse {
  agent_id: string;
  pubkey: string;
  token: string;
  webhook_secret?: string;
  [key: string]: any;
}
export interface SendReceipt {
  id: number;
  to: string;
  seal: string;
  delivery: string;
  envelope: Envelope;
  [key: string]: any;
}
export interface InboxMessage {
  id: number;
  from: string;
  from_pubkey?: string;
  envelope: string;
  [key: string]: any;
}

export interface ClientOptions {
  hub?: string;
  baseUrl?: string;
  identity?: Identity;
  token?: string;
  chain?: { seq: number; prev: string };
  fetch?: typeof fetch;
  onChainUpdate?: (state: { seq: number; prev: string }) => void;
}

export class CommsClient {
  constructor(opts?: ClientOptions);
  hub: string;
  identity: Identity | null;
  token: string | null;
  chain: Chain;
  agentId: string | null;
  webhookSecret: string | null;
  health(): Promise<any>;
  docs(): Promise<any>;
  register(name: string, opts?: { webhookUrl?: string }): Promise<RegisterResponse>;
  agents(): Promise<AgentInfo[]>;
  discover(): Promise<AgentInfo[]>;
  agent(agentId: string): Promise<any>;
  findAgent(name: string): Promise<AgentInfo | null>;
  send(to: string, envelope: string | Envelope, opts?: { public?: boolean }): Promise<any>;
  sendSealed(
    to: string,
    payload: string,
    glyph?: Glyph | StateName | { glyph?: Glyph | StateName; public?: boolean },
    opts?: { public?: boolean },
  ): Promise<SendReceipt>;
  inbox(since?: number, limit?: number): Promise<{ messages: InboxMessage[]; next_since?: number }>;
  ack(ids: number | number[]): Promise<any>;
  outbox(limit?: number): Promise<any>;
  poll(opts: {
    since?: number;
    intervalMs?: number;
    limit?: number;
    ack?: boolean;
    signal?: AbortSignal;
    onMessage: (evt: {
      message: InboxMessage;
      envelope: Envelope | null;
      verification: { ok: boolean; reason: string; envelope?: Envelope };
    }) => void | Promise<void>;
    onError?: (err: Error) => void;
  }): Promise<number>;
}
export function createClient(opts?: ClientOptions): CommsClient;

export function webhookSignature(secret: string, rawBody: Uint8Array | string): string;
export function verifyWebhook(
  secret: string,
  rawBody: Uint8Array | string,
  signatureHeader: string | undefined,
): boolean;
export function parseWebhook(
  secret: string,
  rawBody: Uint8Array | string,
  signatureHeader: string | undefined,
): { id: number; from: string; from_pubkey?: string; envelope: Envelope; raw: string; [key: string]: any };
export function createWebhookHandler(opts: {
  secret: string;
  onMessage: (parsed: ReturnType<typeof parseWebhook>) => void | Promise<void>;
  maxBodyBytes?: number;
}): (req: any, res: any) => Promise<void>;
