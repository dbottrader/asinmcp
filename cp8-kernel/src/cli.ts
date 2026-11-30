import * as readline from 'readline';
import { Blockchain } from './blockchain';
import { Mempool } from './mempool';
import { Wallet } from './wallet';
import { Transaction } from './transaction';
import { satisfiesDifficulty } from './crypto';
import { CONFIG } from './config';

const wallets = new Map<string, Wallet>();
const mempool = new Mempool();

// Genesis wallet, recreated on boot (in-memory kernel — keys are ephemeral unless exported).
const genesisWallet = Wallet.generate('genesis');
wallets.set('genesis', genesisWallet);
const chain = new Blockchain(genesisWallet.address);

console.log(`CP8 kernel booted`);
console.log(`  genesis tx  : ${chain.blocks()[0].transactions[0].id.slice(0, 16)}…`);
console.log(`  tip         : #${chain.height} ${chain.tip.hash.slice(0, 16)}…`);
console.log(`  difficulty  : ${chain.nextDifficulty()} (target ${CONFIG.TARGET_BLOCK_TIME}s/block)`);
console.log(`Type 'help' for commands.`);

const rl = readline.createInterface({ input: process.stdin, output: process.stdout, prompt: 'cp8> ' });
rl.prompt();

function collect(own: string, amount: number): { inputs: { txid: string; vout: number }[]; fee: number } | null {
  const utxos = chain.getUtxosFor(own).filter((u) => u.amount > 0);
  utxos.sort((a, b) => b.amount - a.amount);
  const inputs: { txid: string; vout: number }[] = [];
  let sum = 0;
  for (const u of utxos) {
    inputs.push({ txid: u.txid, vout: u.vout });
    sum += u.amount;
    if (sum >= amount) return { inputs, fee: sum - amount };
  }
  return null;
}

rl.on('line', (line) => {
  const [cmd, ...args] = line.trim().split(/\s+/);
  try {
    switch (cmd) {
      case 'help':
        console.log(`Commands:
  wallet new <name>          create a wallet
  wallet export <name>       show private key (hex)
  wallets                    list wallets + balances
  balance <name|address>     show balance
  send <from> <to> <amount>  build + sign + broadcast-to-mempool a transaction
  mine [n]                   mine n blocks (default 1), including mempool txs
  mempool                    show pending transactions
  chain [n]                  show last n blocks
  verify                     deep re-verify the whole chain
  utxos <name|address>       list UTXOs
  exit                       quit`);
        break;

      case 'wallet': {
        if (args[0] === 'new') {
          const name = args[1] ?? `wallet${wallets.size}`;
          const w = Wallet.generate(name);
          wallets.set(name, w);
          console.log(`created ${name}: ${w.address}`);
        } else if (args[0] === 'export') {
          const w = wallets.get(args[1]);
          w ? console.log(`${args[1]} private key: ${w.privateKey}`) : console.log('no such wallet');
        }
        break;
      }

      case 'wallets':
        for (const [name, w] of wallets) {
          console.log(`${name.padEnd(10)} ${w.address}  balance=${chain.getBalance(w.address)}`);
        }
        break;

      case 'balance': case 'utxos': {
        const target = wallets.get(args[0])?.address ?? args[0];
        if (cmd === 'balance') {
          console.log(`${target}: ${chain.getBalance(target)}`);
        } else {
          console.log(JSON.stringify(chain.getUtxosFor(target), null, 2));
        }
        break;
      }

      case 'send': {
        const from = wallets.get(args[0]);
        const to = wallets.get(args[1])?.address ?? args[1];
        const amount = Number(args[2]);
        if (!from || !to || !Number.isInteger(amount) || amount <= 0) { console.log('usage: send <from> <to> <amount>'); break; }
        const picked = collect(from.address, amount);
        if (!picked) { console.log('insufficient funds (remember coinbase maturity)'); break; }
        const utxoMap = chain.getUtxoSet();
        const tx = Transaction.createSigned(from, picked.inputs, [{ address: to, amount }], utxoMap);
        if (!tx) { console.log('signing failed'); break; }
        const err = mempool.add(tx);
        if (err) { console.log(`rejected: ${err}`); break; }
        console.log(`tx ${tx.id} accepted into mempool (fee ${picked.fee})`);
        break;
      }

      case 'mine': {
        const n = Math.max(1, Number(args[0]) || 1);
        for (let i = 0; i < n; i++) {
          const candidate = chain.buildCandidate(mempool.take(CONFIG.MAX_TX_PER_BLOCK), genesisWallet.address);
          let nonce = 0;
          let block = candidate.seal(nonce);
          while (!satisfiesDifficulty(block.hash, block.header.difficulty)) {
            nonce++;
            block = candidate.seal(nonce);
          }
          const err = chain.addBlock(block);
          if (err) { console.log(`block rejected: ${err}`); break; }
          mempool.remove(block.transactions.map((t) => t.id));
          console.log(`mined #${block.header.index} nonce=${nonce} txs=${block.transactions.length} hash=${block.hash.slice(0, 24)}…`);
        }
        break;
      }

      case 'mempool':
        console.log(`${mempool.size} pending:`);
        for (const tx of mempool.list()) console.log(`  ${tx.id} ins=${tx.inputs.length} outs=${tx.outputs.length}`);
        break;

      case 'chain': {
        const n = Number(args[0]) || 10;
        for (const b of chain.blocks().slice(-n)) {
          console.log(`#${b.header.index} ${b.hash.slice(0, 20)}… txs=${b.transactions.length} diff=${b.header.difficulty}`);
        }
        break;
      }

      case 'verify': {
        const r = chain.verify();
        console.log(r.ok ? '✅ chain valid' : `❌ ${r.errors.length} problem(s):`);
        for (const e of r.errors) console.log(`  - ${e}`);
        break;
      }

      case 'exit': case 'quit':
        rl.close();
        process.exit(0);

      case '':
        break;

      default:
        console.log(`unknown command '${cmd}' — type 'help'`);
    }
  } catch (e) {
    console.log(`error: ${(e as Error).message}`);
  }
  rl.prompt();
});
