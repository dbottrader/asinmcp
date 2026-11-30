/** Global CP8 kernel parameters (consensus-critical). */
export const CONFIG = {
  /** Coinbase subsidy per block (in base units). */
  SUBSIDY: 50,
  /** Target seconds between blocks; used for difficulty adjustment. */
  TARGET_BLOCK_TIME: 10,
  /** Re-target difficulty every N blocks. */
  DAA_INTERVAL: 10,
  /** Minimum difficulty (leading-zero bits via hex prefix). */
  MIN_DIFFICULTY: 1,
  /** Maximum retarget factor per window. */
  DAA_CLAMP: 4,
  /** Coinbase outputs must wait this many confirmations before spending. */
  COINBASE_MATURITY: 5,
  /** Default difficulty of the genesis block. */
  GENESIS_DIFFICULTY: 2,
  /** Message embedded in the genesis coinbase. */
  GENESIS_MESSAGE: 'CP8 Genesis — kernel launched from first principles',
  /** Default REST/P2P port. */
  DEFAULT_PORT: 8333,
  /** Max transactions pulled from the mempool into one block. */
  MAX_TX_PER_BLOCK: 100,
  /** Default miner worker threads. */
  MINING_THREADS: 2,
  /** A coinbase input references this txid. */
  NULL_TXID: '0'.repeat(64),
} as const;
