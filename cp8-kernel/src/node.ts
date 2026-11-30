import * as http from 'http';
import express from 'express';
import { WebSocketServer, WebSocket } from 'ws';
import { Blockchain } from './blockchain';
import { Mempool } from './mempool';
import { Transaction } from './transaction';
import { Miner } from './miner';
import { Block } from './block';
import { CONFIG } from './config';

type Message =
  | { type: 'hello'; height: number; version: string }
  | { type: 'getblocks'; fromHeight: number }
  | { type: 'blocks'; blocks: Block[] }
  | { type: 'tx'; tx: Transaction }
  | { type: 'block'; block: Block }
  | { type: 'ping' };

export class Node {
  readonly app: express.Express;
  readonly server: http.Server;
  private wss: WebSocketServer;
  private peers = new Set<WebSocket>();

  constructor(
    public readonly blockchain: Blockchain,
    public readonly mempool: Mempool,
    public readonly miner: Miner,
    public readonly walletAddress: string,
    port: number = CONFIG.DEFAULT_PORT,
  ) {
    this.app = express();
    this.app.use(express.json({ limit: '5mb' }));

    // ---------- REST ----------
    this.app.get('/chain', (_req, res) => {
      res.json({
        height: this.blockchain.height,
        tip: this.blockchain.tip.hash,
        difficulty: this.blockchain.nextDifficulty(),
        blocks: this.blockchain.blocks(),
      });
    });
    this.app.get('/blocks/:hash', (req, res) => {
      const b = this.blockchain.getBlockByHash(req.params.hash);
      b ? res.json(b) : res.status(404).json({ error: 'not found' });
    });
    this.app.get('/mempool', (_req, res) => res.json(this.mempool.list()));
    this.app.get('/balance/:address', (req, res) => {
      res.json({ address: req.params.address, balance: this.blockchain.getBalance(req.params.address) });
    });
    this.app.get('/utxos/:address', (req, res) => {
      res.json(this.blockchain.getUtxosFor(req.params.address));
    });
    this.app.post('/tx', (req, res) => {
      const result = this.acceptTx(req.body as Transaction);
      result ? res.status(400).json({ error: result }) : res.json({ accepted: true });
    });
    this.app.get('/mine', (_req, res) => {
      this.startMining();
      res.json({ mining: this.miner.isRunning, difficulty: this.blockchain.nextDifficulty() });
    });
    this.app.get('/stop-mining', (_req, res) => {
      this.miner.stop();
      res.json({ mining: false });
    });
    this.app.get('/peers', (_req, res) => res.json({ peers: this.peers.size }));
    this.app.get('/verify', (_req, res) => res.json(this.blockchain.verify()));

    this.server = this.app.listen(port);

    // ---------- WebSocket P2P ----------
    this.wss = new WebSocketServer({ server: this.server, path: '/ws' });
    this.wss.on('connection', (ws) => this.attachPeer(ws));
  }

  private attachPeer(ws: WebSocket): void {
    this.peers.add(ws);
    this.send(ws, { type: 'hello', height: this.blockchain.height, version: 'cp8/0.1' });
    ws.on('message', (raw: Buffer) => {
      let msg: Message;
      try { msg = JSON.parse(raw.toString()); } catch { return; }
      this.onMessage(ws, msg);
    });
    ws.on('close', () => this.peers.delete(ws));
    ws.on('error', () => this.peers.delete(ws));
  }

  private send(ws: WebSocket, msg: Message): void {
    if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(msg));
  }

  broadcast(msg: Message): void {
    for (const ws of this.peers) this.send(ws, msg);
  }

  connectToPeer(url: string): Promise<void> {
    return new Promise((resolve, reject) => {
      const ws = new WebSocket(url);
      ws.on('open', () => { this.attachPeer(ws); resolve(); });
      ws.on('error', reject);
    });
  }

  private onMessage(ws: WebSocket, msg: Message): void {
    switch (msg.type) {
      case 'hello':
        if (msg.height > this.blockchain.height) {
          this.send(ws, { type: 'getblocks', fromHeight: this.blockchain.height + 1 });
        }
        break;
      case 'getblocks':
        this.send(ws, { type: 'blocks', blocks: this.blockchain.blocks().slice(msg.fromHeight) as Block[] });
        break;
      case 'blocks':
        for (const b of msg.blocks) {
          const block = Object.assign(Object.create(Block.prototype), b) as Block;
          if (!this.blockchain.getBlockByHash(block.hash)) {
            const err = this.blockchain.addBlock(block);
            if (!err) { this.mempool.remove(block.transactions.map((t) => t.id)); this.broadcast({ type: 'block', block }); }
          }
        }
        break;
      case 'tx': {
        const tx = msg.tx;
        if (!this.mempool.get(tx.id)) {
          const err = this.acceptTx(tx);
          if (!err) this.broadcast({ type: 'tx', tx });
        }
        break;
      }
      case 'block': {
        const block = msg.block;
        if (!this.blockchain.getBlockByHash(block.hash)) {
          const err = this.blockchain.addBlock(block);
          if (!err) { this.mempool.remove(block.transactions.map((t) => t.id)); this.broadcast(msg); }
        }
        break;
      }
      case 'ping':
        break;
    }
  }

  /** Validate against mempool rules, then broadcast. */
  acceptTx(tx: Transaction): string | null {
    const err = this.mempool.add(tx);
    if (err) return err;
    this.broadcast({ type: 'tx', tx });
    return null;
  }

  startMining(): void {
    if (this.miner.isRunning) return;
    this.mineNext();
  }

  private mineNext(): void {
    const candidate = this.blockchain.buildCandidate(this.mempool.take(CONFIG.MAX_TX_PER_BLOCK), this.walletAddress);
    this.miner.mine(candidate, CONFIG.MINING_THREADS, (ev) => {
      if (ev.type === 'mined') {
        const err = this.blockchain.addBlock(ev.block);
        if (!err) {
          this.mempool.remove(ev.block.transactions.map((t) => t.id));
          this.broadcast({ type: 'block', block: ev.block });
          this.mineNext(); // keep mining
        } else {
          console.error(`mined block rejected: ${err}`);
          this.mineNext();
        }
      } else {
        console.error(`miner error: ${ev.message}`);
      }
    });
  }

  close(): void {
    this.miner.stop();
    for (const ws of this.peers) ws.close();
    this.wss.close();
    this.server.close();
  }
}
