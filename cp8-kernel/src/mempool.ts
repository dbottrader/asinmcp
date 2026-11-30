import { Transaction, utxoKey } from './transaction';

/** Simple first-seen mempool with double-spend detection. */
export class Mempool {
  private txs = new Map<string, Transaction>();

  get size(): number { return this.txs.size; }

  list(): Transaction[] { return [...this.txs.values()]; }

  get(txid: string): Transaction | undefined { return this.txs.get(txid); }

  add(tx: Transaction): string | null {
    if (tx.isCoinbase) return 'coinbase not allowed in mempool';
    if (this.txs.has(tx.id)) return 'duplicate tx';
    const seen = new Set<string>();
    for (const tx2 of this.txs.values()) {
      for (const i of tx2.inputs) seen.add(utxoKey(i.txid, i.vout));
    }
    for (const i of tx.inputs) {
      if (seen.has(utxoKey(i.txid, i.vout))) return `double spend of ${utxoKey(i.txid, i.vout)}`;
    }
    this.txs.set(tx.id, tx);
    return null;
  }

  take(max: number): Transaction[] {
    return this.list().slice(0, max);
  }

  remove(ids: string[]): void {
    for (const id of ids) this.txs.delete(id);
  }
}
