import { sha256, merkleRoot, satisfiesDifficulty } from './crypto';
import { Transaction } from './transaction';

export interface BlockHeader {
  index: number;
  prevHash: string;
  merkleRoot: string;
  timestamp: number;
  difficulty: number;
  nonce: number;
}

export class Block {
  constructor(
    public readonly header: BlockHeader,
    public readonly transactions: Transaction[],
    public hash: string,
  ) {}

  headerPayload(): string {
    const h = this.header;
    return [h.index, h.prevHash, h.merkleRoot, h.timestamp, h.difficulty, h.nonce].join('|');
  }

  computeHash(): string {
    return sha256(this.headerPayload());
  }

  static computeMerkle(txs: Transaction[]): string {
    return merkleRoot(txs.map((t) => t.id));
  }

  static build(index: number, prevHash: string, transactions: Transaction[], difficulty: number, timestamp = Date.now()): Block {
    const header: BlockHeader = {
      index,
      prevHash,
      merkleRoot: Block.computeMerkle(transactions),
      timestamp,
      difficulty,
      nonce: 0,
    };
    const block = new Block(header, transactions, '');
    block.hash = block.computeHash();
    return block;
  }

  seal(nonce: number): Block {
    const header: BlockHeader = { ...this.header, nonce };
    const block = new Block(header, this.transactions, '');
    block.hash = block.computeHash();
    return block;
  }

  hasValidPoW(): boolean {
    return this.hash === this.computeHash() && satisfiesDifficulty(this.hash, this.header.difficulty);
  }
}
