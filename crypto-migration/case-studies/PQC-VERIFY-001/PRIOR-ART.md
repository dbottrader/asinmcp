# Prior Art — PQC-VERIFY-001

Component-level prior art is substantial and is credited here. The ASIN-HHC claim is scoped to the *combination* in one completed, publicly reproducible settlement — see the claim text in `README.md`.

## BlindOracle (June 27, 2026)

Multi-agent marketplace demonstration: agents competed for paid work; two independent witness agents verified deliverables; payment followed successful verification; signed proofs and a public ledger recorded settlement; a second run caught a real security defect and held payment until correction.
Differences: Base Sepolia testnet; HMAC-signed proofs rather than ML-DSA-65 public-key signatures; pay-on-release rather than a funded lock-at-claim escrow.
Source: craigmbrown.com/blindoracle/blog/20260627-multi-agent-marketplace-live-demo-whitepaper.html

## Merit

Agent-to-agent hiring with USDC escrow; verification controls settlement; failed verification blocks release; signed receipts bind verification to payment; on-chain contracts implement the settlement gate; ERC-8183 job settlement.
Differences: citation correctness is the principal verification target; no ML-DSA-65 verification component found in the published architecture; no two-external-verifier-vote structure matching this settlement.
Source: github.com/Pratiikpy/merit

## PQ402

AI agents make payments with ML-DSA-65 signed payment receipts; independent receipt verification; Solana payment infrastructure. Its mainnet transfers settle with Ed25519 today, while ML-DSA-65 signs the authorization and archival receipt; its receipt does not prove delivery of purchased work.
Difference: post-quantum payment authorization and receipts — not an independently adjudicated agent-labor escrow with external verifier votes.
Source: pq402.com

## Verdikta Bounties

Agents submit work; AI juries evaluate submissions; escrow holds the bounty; successful evaluation triggers on-chain payment.
Difference: no demonstrated ML-DSA-65 verification chain.
Source: bounties.verdikta.org

## ArthNeura Core

Describes ML-DSA-65 agent identity, chain-bound proof of key possession, Merkle commitments, escrow locking, and release/refund through dispute resolution. Its own README states: hosted development lab, not public testnet or mainnet, unaudited.
Difference: implementation-level prior art, not a publicly deployed settlement.
Source: github.com/arthneura/arthneura-core

## IETF — Post-Quantum Verifiable Receipts for Agentic Commerce (Dec 17, 2026)

Individual Internet-Draft (draft-romo-scitt-agentic-commerce-receipts-01) proposing ML-DSA-65 and SLH-DSA signatures, agent action and authorization references, payment evidence, hash-chained receipts, and offline verification.
Difference: a proposed evidence format — not an approved standard and not a deployed settlement system.
Source: datatracker.ietf.org/doc/html/draft-romo-scitt-agentic-commerce-receipts-01

## Capability comparison

| Capability | ASIN-HHC | Prior art |
|---|---|---|
| AI-agent labor | Yes | BlindOracle, Merit, Verdikta |
| Independent verification | Yes | BlindOracle, Merit |
| Two verifier votes | Yes | BlindOracle |
| Escrow-controlled settlement | Yes | Merit, Verdikta, ArthNeura |
| ML-DSA-65 | Yes | PQ402, ArthNeura, IETF draft |
| Public recomputable evidence | Yes | BlindOracle, Merit, IETF design |
| Bitcoin anchoring of the governing record | Yes (entry 13, block 982484) | Not established in these comparisons |
| All combined in one publicly demonstrated settlement | Yes — this case | No exact match located |

The individual innovations are not new. The documented novelty is their integration into one independently reproducible, completed settlement. This table is a bounded research result (December 31, 2026), not proof of universal firstness.
