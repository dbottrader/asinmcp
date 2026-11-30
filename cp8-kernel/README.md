# CP8 Crypto Kernel

A Bitcoin-like blockchain built from first principles in TypeScript: SHA-256 proof-of-work, secp256k1 ECDSA wallets (Base58Check addresses), a UTXO ledger, mempool with double-spend detection, difficulty retargeting, coinbase maturity, a multi-threaded miner, an Express REST API, WebSocket P2P, and an interactive CLI. In-memory by design — a kernel, not a production chain.

**Provenance:** authored by Kimi (Moonshot) for Dennis Christie from his CP8 Crypto Kernel launch plan, in his Kimi thread "CP8 Crypto Kernel Review". Recovered in full from that thread on 2026-11-30 after the chat paste truncated mid-file, assembled and verified on the ASIN-HHC VM by Ace. Part of the ASIN-HHC / CP8 open-source body of work (MIT).

## Build & launch

```bash
npm install
npm run build
npm start        # API node on :8333 (CP8_PORT to change; CP8_PEER=ws://host:port/ws to join a peer)
npm run cli      # interactive kernel
```

## Verified smoke test (2026-11-30, this repo's code)

CLI: `mine 6` → `wallet new alice` → `send genesis alice 20` → `mine` → `verify` → `balance alice`

- Blocks #1–#7 mined, all hashes satisfying difficulty
- `verify` → ✅ chain valid
- `balance alice` → 20

API node: `GET /chain`, `GET /verify` → `{"ok":true,"errors":[]}`, `GET /mine` mined continuously to height 43 in ~7 s before `GET /stop-mining`.

## Fixes applied during assembly (Ace, 2026-11-30)

The code is Kimi's as authored, with five minimal repairs needed to run it under this environment's toolchain — each is commented at the site of the change:

1. **Genesis is mined at boot** (`blockchain.ts`) — as authored, genesis sat at nonce 0 and the kernel's own `verify()` rejected it ("genesis PoW invalid").
2. **Miner worker rehydrates the block template** (`miner.worker.ts`) — class methods do not survive `worker_threads` structured clone; the miner crashed with "template.seal is not a function".
3. **Miner cleanup runs before the mined callback** (`miner.ts`) — otherwise continuous mining halted after one block ("miner already running").
4. **Buffer typing in the merkle tree** (`crypto.ts`) — annotation for current `@types/node`.
5. **Express default import + port typing** (`node.ts`) — for current `@types/express` under `strict`.

## Known design quirks (as authored, left unchanged)

- **Difficulty retarget mixes units:** block timestamps are milliseconds (`Date.now()`) while `TARGET_BLOCK_TIME` is documented in seconds, so at machine mining speeds the retarget walks difficulty down instead of up.
- **CLI `send` creates no change output:** sending 20 from a 50-unit UTXO puts the remaining 30 into the fee, which the miner collects. Balances still reconcile exactly.
- **In-memory state:** wallets and chain vanish on restart unless keys are exported (`wallet export <name>` in the CLI).

## Layout

```
src/config.ts      consensus parameters
src/crypto.ts      sha256, canonical JSON, merkle root, Base58Check, PoW check
src/wallet.ts      secp256k1 wallets
src/transaction.ts UTXO transactions, signing, consensus validation
src/block.ts       block header + hash + merkle
src/mempool.ts     first-seen mempool, double-spend detection
src/blockchain.ts  chain state, difficulty, candidate builder, deep verify
src/miner.ts       multi-threaded PoW miner
src/miner.worker.ts nonce-range worker
src/node.ts        REST API + WebSocket P2P node
src/cli.ts         interactive kernel
src/index.ts       node entry point
```
