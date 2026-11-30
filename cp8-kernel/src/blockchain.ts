import { Block } from './block';
import { Transaction, utxoKey } from './transaction';
import { CONFIG } from './config';

export class Blockchain {
  private chain: Block[] = [];
  private utxos: Map<string, import('./transaction').TxOutput> = new Map();
  /** Coinbase transaction id -> block height (for maturity checks). */
  private coinbaseHeights: Map<string, number> = new Map();

  /** Create the chain with a freshly computed genesis block paying `address`. */
  constructor(genesisAddress: string) {
    const coinbase = Transaction.createCoinbase(genesisAddress, CONFIG.SUBSIDY, CONFIG.GENESIS_MESSAGE);
    let genesis = Block.build(0, '0'.repeat(64), [coinbase], CONFIG.GENESIS_DIFFICULTY, 1700000000000);
    // Mine the genesis block so its hash satisfies GENESIS_DIFFICULTY (verify() checks it).
    let nonce = 0;
    while (genesis.hash !== genesis.computeHash() || !genesis.hash.startsWith('0'.repeat(CONFIG.GENESIS_DIFFICULTY))) {
      genesis = genesis.seal(nonce++);
    }
    this.applyBlock(genesis);
  }

  get height(): number { return this.chain.length - 1; }
  get tip(): Block { return this.chain[this.chain.length - 1]; }
  blocks(): readonly Block[] { return this.chain; }
  getUtxoSet(): Map<string, import('./transaction').TxOutput> { return this.utxos; }

  getBlockByHash(hash: string): Block | undefined {
    return this.chain.find((b) => b.hash === hash);
  }

  getDifficulty(index: number): number {
    if (index === 0) return CONFIG.GENESIS_DIFFICULTY;
    const prevIndex = index - 1;
    if (index % CONFIG.DAA_INTERVAL !== 0) {
      return this.chain[prevIndex].header.difficulty;
    }
    // Retarget at block heights that are multiples of DAA_INTERVAL.
    const windowStart = index - CONFIG.DAA_INTERVAL;
    const startBlock = windowStart >= 0 ? this.chain[windowStart] : this.chain[0];
    const endBlock = this.chain[prevIndex];
    const actual = Math.max(1, endBlock.header.timestamp - startBlock.header.timestamp);
    const expected = CONFIG.TARGET_BLOCK_TIME * CONFIG.DAA_INTERVAL;
    const prev = endBlock.header.difficulty;
    let next = Math.round((prev * expected) / actual);
    next = Math.min(prev * CONFIG.DAA_CLAMP, Math.max(prev / CONFIG.DAA_CLAMP, next));
    return Math.max(CONFIG.MIN_DIFFICULTY, Math.min(6, next));
  }

  /** Difficulty required for the NEXT block. */
  nextDifficulty(): number {
    return this.getDifficulty(this.height + 1);
  }

  /** Build a candidate block (unmined) from the mempool. Coinbase pays `minerAddress`. */
  buildCandidate(mempoolTxs: Transaction[], minerAddress: string): Block {
    const subsidy = CONFIG.SUBSIDY;
    const height = this.height + 1;
    const coinbase = Transaction.createCoinbase(minerAddress, subsidy, `cp8 block ${height}`);

    // Apply txs against a scratch view to compute fees.
    const view = new Map(this.utxos);
    const included: Transaction[] = [];
    let fees = 0;
    for (const tx of mempoolTxs) {
      const inSum = tx.inputs.reduce((s, i) => s + (view.get(utxoKey(i.txid, i.vout))?.amount ?? 0), 0);
      const outSum = tx.outputs.reduce((s, o) => s + o.amount, 0);
      const err = Transaction.validate(tx, view, height, CONFIG.COINBASE_MATURITY, this.coinbaseHeights);
      if (!err && inSum >= outSum) {
        included.push(tx);
        fees += inSum - outSum;
      }
    }
    coinbase.outputs[0].amount = subsidy + fees;
    Transaction.refreshId(coinbase);
    return Block.build(height, this.tip.hash, [coinbase, ...included], this.nextDifficulty());
  }

  /** Full block validation against current state. Returns null on success. */
  validateBlock(block: Block): string | null {
    const expected = this.chain.length;
    if (block.header.index !== expected) return `bad index ${block.header.index}, expected ${expected}`;
    if (block.header.prevHash !== this.tip.hash) return 'prevHash does not match tip';
    if (block.header.difficulty !== this.nextDifficulty()) {
      return `bad difficulty ${block.header.difficulty}, expected ${this.nextDifficulty()}`;
    }
    if (Block.computeMerkle(block.transactions) !== block.header.merkleRoot) return 'merkle mismatch';
    if (!block.hasValidPoW()) return 'insufficient proof of work';
    if (block.transactions.length === 0) return 'empty block';

    const coinbase = block.transactions[0];
    if (!coinbase.isCoinbase) return 'first transaction must be coinbase';
    for (const i of coinbase.inputs) {
      if (i.signature !== null || i.publicKey !== null) return 'coinbase input must be unsigned';
    }

    const height = block.header.index;
    const view = new Map(this.utxos);
    let feeSum = 0;
    for (let t = 1; t < block.transactions.length; t++) {
      const tx = block.transactions[t];
      if (tx.isCoinbase) return 'coinbase not in position 0';
      const inSum = tx.inputs.reduce((s, i) => s + (view.get(utxoKey(i.txid, i.vout))?.amount ?? 0), 0);
      const outSum = tx.outputs.reduce((s, o) => s + o.amount, 0);
      const err = Transaction.validate(tx, view, height, CONFIG.COINBASE_MATURITY, this.coinbaseHeights);
      if (err) return err;
      feeSum += inSum - outSum;
    }

    // Coinbase value: subsidy + fees.
    const cbOut = coinbase.outputs.filter((o) => !o.address.startsWith('DATA:')).reduce((s, o) => s + o.amount, 0);
    if (cbOut > CONFIG.SUBSIDY + feeSum) {
      return `coinbase claims ${cbOut}, allowed ${CONFIG.SUBSIDY + feeSum}`;
    }
    return null;
  }

  /** Append a fully valid block. Returns null on success, error string otherwise. */
  addBlock(block: Block): string | null {
    const err = this.validateBlock(block);
    if (err) return err;
    this.applyBlock(block);
    return null;
  }

  private applyBlock(block: Block): void {
    const height = block.header.index;
    for (const tx of block.transactions) {
      if (tx.isCoinbase) {
        this.coinbaseHeights.set(tx.id, height);
      } else {
        for (const i of tx.inputs) this.utxos.delete(utxoKey(i.txid, i.vout));
      }
      for (let vout = 0; vout < tx.outputs.length; vout++) {
        this.utxos.set(utxoKey(tx.id, vout), tx.outputs[vout]);
      }
    }
    this.chain.push(block);
  }

  /** Balance of an address over the current UTXO set. */
  getBalance(address: string): number {
    let sum = 0;
    for (const o of this.utxos.values()) {
      if (o.address === address && !o.address.startsWith('DATA:')) sum += o.amount;
    }
    return sum;
  }

  getUtxosFor(address: string): { txid: string; vout: number; amount: number }[] {
    const out: { txid: string; vout: number; amount: number }[] = [];
    for (const [key, o] of this.utxos) {
      if (o.address === address) {
        const [txid, vout] = key.split(':');
        out.push({ txid, vout: Number(vout), amount: o.amount });
      }
    }
    return out;
  }

  /** Deep re-verification of the entire chain from genesis. */
  verify(): { ok: boolean; errors: string[] } {
    const errors: string[] = [];
    const savedChain = this.chain;
    this.chain = [];
    this.utxos = new Map();
    this.coinbaseHeights = new Map();
    try {
      for (const block of savedChain) {
        if (block.header.index === 0) {
          if (block.header.prevHash !== '0'.repeat(64)) errors.push('genesis prevHash nonzero');
          if (Block.computeMerkle(block.transactions) !== block.header.merkleRoot) errors.push('genesis merkle mismatch');
          if (!block.hasValidPoW()) errors.push('genesis PoW invalid');
          if (!block.transactions[0]?.isCoinbase) errors.push('genesis first tx not coinbase');
          this.applyBlock(block);
        } else {
          const err = this.validateBlock(block);
          if (err) errors.push(`block ${block.header.index}: ${err}`);
          else this.applyBlock(block);
        }
      }
      if (errors.length > 0) this.chain = savedChain;
    } catch (e) {
      errors.push(`exception: ${(e as Error).message}`);
      this.chain = savedChain;
    }
    return { ok: errors.length === 0, errors };
  }
}
