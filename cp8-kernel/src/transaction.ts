import { sha256, canonical, addressFromPublicKey } from './crypto';
import { Wallet } from './wallet';
import { CONFIG } from './config';

export interface TxInput {
  /** Previous transaction id; CONFIG.NULL_TXID for coinbase. */
  txid: string;
  /** Index of the output being spent. */
  vout: number;
  /** hex DER signature over the sighash (null for coinbase). */
  signature: string | null;
  /** hex public key of the signer (null for coinbase). */
  publicKey: string | null;
}

export interface TxOutput {
  address: string;
  amount: number; // base units
}

export type UtxoMap = Map<string, TxOutput>;

export const utxoKey = (txid: string, vout: number): string => `${txid}:${vout}`;

export class Transaction {
  constructor(
    public readonly inputs: TxInput[],
    public readonly outputs: TxOutput[],
    public readonly timestamp: number,
    public id: string,
  ) {}

  get isCoinbase(): boolean {
    return this.inputs.length === 1 && this.inputs[0].txid === CONFIG.NULL_TXID;
  }

  /** The data that gets signed: everything except signatures/publicKeys. */
  sighash(): string {
    const stripped = {
      inputs: this.inputs.map((i) => ({ txid: i.txid, vout: i.vout })),
      outputs: this.outputs,
      timestamp: this.timestamp,
    };
    return canonical(stripped);
  }

  computeId(): string {
    return sha256(canonical({
      inputs: this.inputs.map((i) => ({ txid: i.txid, vout: i.vout, signature: i.signature, publicKey: i.publicKey })),
      outputs: this.outputs,
      timestamp: this.timestamp,
    }));
  }

  static refreshId(tx: Transaction): Transaction {
    tx.id = tx.computeId();
    return tx;
  }

  static createCoinbase(address: string, amount: number, message: string): Transaction {
    const tx = new Transaction(
      [{ txid: CONFIG.NULL_TXID, vout: 0xffffffff, signature: null, publicKey: null }],
      [{ address, amount }],
      Date.now(),
      '',
    );
    // Embed the message as a data output (amount 0, address = DATA:<hex>).
    tx.outputs.push({ address: `DATA:${Buffer.from(message, 'utf8').toString('hex')}`, amount: 0 });
    return Transaction.refreshId(tx);
  }

  /**
   * Build and sign a spend. `utxos` must contain every referenced output and the
   * wallet must own them. Returns null when inputs are missing/foreign.
   */
  static createSigned(
    wallet: Wallet,
    inputs: { txid: string; vout: number }[],
    outputs: TxOutput[],
    utxos: UtxoMap,
  ): Transaction | null {
    const tx = new Transaction(
      inputs.map((i) => ({ txid: i.txid, vout: i.vout, signature: null, publicKey: null })),
      outputs,
      Date.now(),
      '',
    );
    const data = tx.sighash();
    for (const input of tx.inputs) {
      const prev = utxos.get(utxoKey(input.txid, input.vout));
      if (!prev || prev.address !== wallet.address) return null;
      input.signature = wallet.sign(data);
      input.publicKey = wallet.publicKey;
    }
    return Transaction.refreshId(tx);
  }

  /**
   * Consensus validation against a UTXO view:
   *  - spends: inputs exist, not already spent in `view`, signature + address match,
   *    coinbase maturity respected, sum(inputs) >= sum(outputs)
   *  - `view` is mutated: spent inputs removed, new outputs added.
   */
  static validate(
    tx: Transaction,
    view: UtxoMap,
    height: number,
    maturity: number,
    coinbaseHeights: Map<string, number>,
  ): string | null {
    if (tx.isCoinbase) {
      if (tx.inputs.length !== 1) return 'coinbase must have exactly one input';
      for (const o of tx.outputs) {
        if (o.amount <= 0 && !o.address.startsWith('DATA:')) return 'coinbase output must be positive';
      }
      return null;
    }

    if (tx.inputs.length === 0) return 'no inputs';
    if (tx.outputs.length === 0) return 'no outputs';
    for (const o of tx.outputs) {
      if (!Number.isInteger(o.amount) || o.amount <= 0) return `invalid output amount ${o.amount}`;
    }

    let inSum = 0;
    const data = tx.sighash();
    for (const input of tx.inputs) {
      if (input.txid === CONFIG.NULL_TXID) return 'null txid in regular input';
      const key = utxoKey(input.txid, input.vout);
      const prev = view.get(key);
      if (!prev) return `missing utxo ${key}`;
      if (prev.address.startsWith('DATA:')) return 'cannot spend data output';
      if (!input.signature || !input.publicKey) return 'input not signed';
      if (!Wallet.verify(input.publicKey, data, input.signature)) return `bad signature for ${key}`;
      if (addressFromPublicKey(input.publicKey) !== prev.address) return `key does not own ${key}`;
      const prevHeight = coinbaseHeights.get(input.txid);
      if (prevHeight !== undefined && prevHeight !== 0 && height - prevHeight < maturity) {
        return `immature coinbase spend of ${key}`;
      }
      inSum += prev.amount;
      view.delete(key);
    }

    const outSum = tx.outputs.reduce((s, o) => s + o.amount, 0);
    if (inSum < outSum) return `spends ${outSum} but only ${inSum} available`;
    for (let vout = 0; vout < tx.outputs.length; vout++) {
      view.set(utxoKey(tx.id, vout), tx.outputs[vout]);
    }
    return null;
  }
}
