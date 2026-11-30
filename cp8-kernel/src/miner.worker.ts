import { parentPort, workerData } from 'worker_threads';
import { Block } from './block';
import { satisfiesDifficulty } from './crypto';

const { template, startNonce } = workerData as { template: Block; startNonce: number };

// workerData arrives via structured clone — rehydrate the plain object into a
// real Block so its methods (seal/computeHash) exist.
const tpl = Object.assign(Object.create(Block.prototype), template) as Block;

let nonce = startNonce;
while (true) {
  const block = tpl.seal(nonce);
  if (satisfiesDifficulty(block.hash, block.header.difficulty)) {
    parentPort!.postMessage({ nonce, hash: block.hash });
    break;
  }
  nonce++;
}
