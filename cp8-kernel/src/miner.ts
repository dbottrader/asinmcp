import { Worker } from 'worker_threads';
import { Block } from './block';
import { CONFIG } from './config';

export type MinerEvent =
  | { type: 'mined'; block: Block }
  | { type: 'error'; message: string };

/**
 * Multi-threaded proof-of-work miner. Spawns N workers over disjoint nonce
 * ranges; the first to satisfy the difficulty wins and the rest are terminated.
 */
export class Miner {
  private workers: Worker[] = [];
  private running = false;

  get isRunning(): boolean { return this.running; }

  /** Mine `template`; callback fires exactly once. */
  mine(template: Block, threads = CONFIG.MINING_THREADS, onEvent: (e: MinerEvent) => void): void {
    if (this.running) { onEvent({ type: 'error', message: 'miner already running' }); return; }
    this.running = true;
    let done = false;
    let finished = 0;
    const total = Math.max(1, threads);
    const cleanup = () => { for (const w of this.workers) void w.terminate(); this.workers = []; this.running = false; };

    for (let i = 0; i < total; i++) {
      const worker = new Worker(__dirname + '/miner.worker.js', {
        workerData: { template, startNonce: (i * 0x100000000 / total) | 0 },
      });
      this.workers.push(worker);
      worker.on('message', (msg: { nonce: number; hash: string }) => {
        if (done) return;
        done = true;
        const block = template.seal(msg.nonce);
        cleanup(); // reset `running` before the callback (it may immediately mine again)
        onEvent({ type: 'mined', block });
      });
      worker.on('exit', () => {
        finished++;
        if (finished === total && !done) { onEvent({ type: 'error', message: 'workers exited without result' }); cleanup(); }
      });
      worker.on('error', (err) => {
        if (!done) { done = true; onEvent({ type: 'error', message: err.message }); cleanup(); }
      });
    }
  }

  /** Cooperative stop (e.g. when a new block arrives from the network). */
  stop(): void {
    for (const w of this.workers) void w.terminate();
    this.workers = [];
    this.running = false;
  }
}
