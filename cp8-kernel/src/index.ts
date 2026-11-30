import { Blockchain } from './blockchain';
import { Mempool } from './mempool';
import { Wallet } from './wallet';
import { Miner } from './miner';
import { Node } from './node';
import { CONFIG } from './config';

/** Boot: genesis -> wallet -> API node. */
async function main(): Promise<void> {
  const wallet = Wallet.generate('node');
  const chain = new Blockchain(wallet.address);
  const mempool = new Mempool();
  const miner = new Miner();
  const port = Number(process.env.CP8_PORT) || CONFIG.DEFAULT_PORT;
  const node = new Node(chain, mempool, miner, wallet.address, port);

  console.log(`CP8 node listening on :${port}`);
  console.log(`  genesis #0 ${chain.tip.hash.slice(0, 24)}…`);
  console.log(`  node wallet ${wallet.address}`);
  console.log(`  REST :${port}/chain  P2P ws://localhost:${port}/ws`);

  const seed = process.env.CP8_PEER;
  if (seed) {
    await node.connectToPeer(seed);
    console.log(`connected to seed peer ${seed}`);
  }

  process.on('SIGINT', () => { node.close(); process.exit(0); });
}

main().catch((e) => { console.error(e); process.exit(1); });
