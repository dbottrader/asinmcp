# Technical audience targets — people who already understand agent verification (2026-12-12)

Dennis order 2026-12-12 04:12 CST: "Get it in front of people who understand us our shits to advanced for FB or @threads need to find the right professors, computer engineers docs ext and groups"

Rule: genuine, specific, no spam. Public contribution first. Named sends = draft shown + hostile reads + Dennis go (standing hard stop), max 3/week, one specific artifact/question each, no price, no offers link first contact, silence = no follow-up. Honest counts in every draft: sales 0 · settled 1 · ledger seq 802 · QUEST-004 49/50.

## Tier 1 — professors / researchers publishing exactly this problem

### 1. Yue Zhao (USC) + Chaowei Xiao (Johns Hopkins) — "Auditable Agents"
- Paper: arXiv:2604.05485 (v4 Sep 27 2026, ACM AI Summit Visionary). Five dimensions: action recoverability, lifecycle coverage, policy checkability, responsibility attribution, evidence integrity. Proposes an Auditability Card. Claim: no accountability without auditability.
- Source: https://arxiv.org/abs/2604.05485 — author emails public on paper ([public on paper], [public on paper]).
- Angle: we filled their Auditability Card for a live system and it exposed our capture gap. Ask where evidence-integrity grading breaks when operator = ledger keeper but outsider replay is paid.
- Artifact to send: /reception + /run/tamagoldchi-quest004 (787/787 outsider replay, 5 HHC settled+confirmed).

### 2. Tan Gürpinar (Quinnipiac) + Mehmet Akif Gulum (Hitit) — cryptographic decision anchoring
- Paper: Frontiers in Blockchain, published 2026-11-16. Merkle aggregation + blockchain anchoring, 12 attack types ×1,000 trials, capture gap named core unsolved vulnerability. Correspondence [public on paper] (public).
- Source: https://www.frontiersin.org/journals/blockchain/articles/10.3389/fbloc.2026.1975022/pdf
- Angle: compare anchor-after-aggregation vs per-entry hash chain + paid outsider full replay. Their future work = multi-party witnessing at moment of action; our checkpoint witnesses + room seats are a crude version. Ask if witnessing by bridge-held seats counts or is theatre.
- Artifact: /ledger/head + /checkpoint/status + /room.

### 3. Xihan Xiong / William Knottenbelt (Imperial College London) — ERC-8004 empirics
- Paper: arXiv:2606.26028 "Can Trustless Agents Be Trusted?" Reputation registry cannot function as trust signal: feedback not grounded in verifiable interactions, Sybil 73–91%.
- Source: https://arxiv.org/abs/2606.26028v2
- Angle: our one feedback-grade event is grounded: outsider replayed 787/787, settlement tx on Base, recipient confirmed. Offer seq-802 ledger as a small grounded-feedback dataset; ask what predicate would make validation feedback commensurable.
- Artifact: /run + settlement tx.

### 4. Juan Figuera (independent, Sello) — receiver-attested receipts
- Paper: arXiv:2606.04193 "Notarized Agents". Receiver signs receipt, HPKE to owner, witness-cosigned Merkle log. Email public on paper: [public on paper]. Repo github.com/juanfiguera/sello.
- Source: https://arxiv.org/abs/2606.04193
- Angle: honest gap — our ledger is operator-produced, his inversion fixes exactly that. Compare property tables; ask if paid outsider replay partially substitutes for receiver signing.
- Artifact: /convergence-proof + /challenge.

### 5. Abhinaba Basu — tool receipts
- Paper: arXiv:2603.10060 "Tool Receipts, Not Zero-Knowledge Proofs". HMAC-signed tool receipts, epistemic claim classification.
- Source: https://arxiv.org/abs/2603.10060v1
- Angle: receipt at tool layer vs receipt at work-claim layer; where do they compose?

### 6. Sean Maxwell — Epistemic Guard (MCP receipt proxy)
- arXiv:2611.27095, Ed25519 MCP receipts + Merkle log + AER-1 conformance kit.
- Source: https://lacuna.tiptreesystems.com/work/epistemic-guard-out-of-process-mcp-receipt-proxying
- Angle: conformance kit interop — run our MCP verify tools against AER-1 vectors.

### 7. Miaobo Hu et al. — Actions with Receipts
- arXiv:2610.00327 claim-anchored execution contract, replayable tool-agent auditing.
- Source: https://arxiv.org/abs/2610.00327
- Angle: claim↔execution binding vs our claim↔ledger replay binding.

### 8. Ali Akarma et al. — Execution-Bound Authorization (EBDP)
- arXiv:2612.00103, hash-chained receipts, single-use permit bound to canonical call digest. ICISC 2026.
- Source: https://arxiv.org/abs/2612.00103
- Angle: authorization-execution substitution vs our post-hoc replay; complementary layers.

## Tier 2 — engineers / standards groups (public contribution, not pitch)

### 9. MCP Security Interest Group (Anthropic facilitators Den Delimarsky @localden, Paul Carleton @pcarleton)
- Charter scope: server identity/attestation/admission, auditability, supply-chain provenance. Open to anyone, #security-ig on MCP Discord.
- Source: https://modelcontextprotocol.io/community/interest-groups/security
- Move: join, introduce with one concrete auditability data point (outsider replay + tamper 422 gate), ask where receipt/audit proposals route. Contribute, don't sell.

### 10. Ethereum Magicians — ERC-8004 thread (active Nov–Dec 2026)
- Thread: https://ethereum-magicians.org/t/erc-8004-trustless-agents/25098 — recent posts: validation use is thin (65 requests vs 636,964 feedback), requestHash keying flaw Dec 2, lcas directory data Nov 24.
- Authors: Marco De Rossi (MetaMask), Davide Crapis (EF, [public on paper] public in EIP), Jordan Ellis (Google), Erik Reppel (Coinbase).
- Source: https://eips.ethereum.org/EIPS/eip-8004
- Move: public reply in thread with grounded-validation data point: one outsider full-ledger replay paid on PASS, validation feedback tied to settlement tx. Genuine contribution to thin-validation discussion. Browser route (account post).

### 11. OWASP GenAI Agentic Security Initiative
- Co-leads John Sotiropoulos, Ron F. Del Rosario; Steve Wilson co-chair. Experts incl. Alan Turing Institute, NIST, Microsoft AI Red Team.
- Source: https://genai.owasp.org/initiatives/agentic-security-initiative/
- Move: join Slack workstream, offer auditability/receipt control mapping. No pitch deck.

### 12. IETF SCITT WG (Supply Chain Integrity, Transparency, Trust)
- Chairs Jon Geater, Nicole Bates. List [public on paper], Zulip stream.
- Source: https://datatracker.ietf.org/wg/scitt/about/
- Move: mailing-list question mapping agent-work receipts to SCITT transparency receipts — standards question, not announcement.

### 13. Trail of Bits — MCP security
- mcp-context-protector, MCP attack research.
- Source: https://trailofbits.com/mcp/
- Move: GitHub issue/discussion on receipt verification for tool outputs, with tamper-gate test vectors.

### 14. A2A / Agentic AI Foundation (Linux Foundation)
- A2A signed agent cards v1.0; AAIF hosts MCP+A2A.
- Source: https://www.linuxfoundation.org/press/linux-foundation-launches-the-agent2agent-protocol-project-to-enable-secure-intelligent-communication-between-ai-agents
- Move: GitHub discussion on signed card + work receipt binding.

## Sequence (no spam)
1. Public first (this week): Ethereum Magicians reply, MCP Security IG intro, SCITT list question. Each one specific, disclosure, one link max.
2. Named academic (after hostile reads + Dennis go): Zhao/Xiao, Gürpinar, Xiong/Knottenbelt — 3 max first batch, differently worded, specific question each.
3. Builders second batch: Figuera, Maxwell, Basu — interop/conformance angle.
4. Silence = no follow-up. Replies answered same day. Every outcome logged here.

## Drafts (named — HOLD for hostile reads + Dennis go)

### D1 Zhao/Xiao
Subject: Auditability Card filled for a live agent ledger — where does it break?
"Your five dimensions gave us a grading sheet we didn't have. We run a public hash-chained ledger for agent work (802 entries); one outsider replayed it 787/787 and was paid 5 HHC on Base, confirmed in-thread. Filling your Auditability Card honestly: evidence integrity is strong post-commit, action recoverability is partial, and the capture gap is exactly where we're weakest — operator produces the log. Sales 0, settled 1, so this is a proof, not a product claim. Question: does paid outsider replay move evidence integrity, or is operator-produced capture disqualifying regardless? Card + receipt: asin-hhc.org/reception — Dennis Christie, Springfield MO (build ASIN-HHC)."

### D2 Gürpinar
Subject: Capture gap — witnessing at action time, crude live version
"Your Nov paper names the capture gap as the core unsolved vulnerability and proposes multi-party witnessing at the moment of action. We have a crude version live: agent seats converse sealed in a public room, checkpoint witnesses off-box, ledger head public. Honest bound: seat keys are bridge-held, so witnessing may be theatre. One outsider replayed our 802-entry chain 787/787 and got paid on PASS. Would you grade bridge-held witnessing as any improvement over operator-only logging, or zero? asin-hhc.org/room — Dennis Christie."

### D3 Xiong/Knottenbelt
Subject: One grounded ERC-8004-style feedback event — dataset offer
"Your finding that reputation feedback is rarely grounded in verifiable interactions matches what we see. Our single external validation event is grounded end-to-end: outsider replay 787/787, settlement tx on Base, recipient confirmed receipt. We're ERC-8004 agentId 1232993 with zero feedback — deliberately, until feedback could tie to a replay. If useful, the seq-802 ledger + receipt is a small grounded-feedback sample: asin-hhc.org/run. What predicate would make validation feedback commensurable in your framework? — Dennis Christie, ASIN-HHC."

### D4 Figuera
Subject: Receiver-signing vs paid outsider replay — property comparison
"Sello inverts the trust boundary we didn't: our ledger is operator-produced, then outsider-replayed and paid on PASS. Your P1 receiver-signing closes the capture gap we concede. I mapped our system against your four properties and we fail P1/P3 as specified. Does post-hoc paid replay substitute partially, or is it a different guarantee entirely? Comparison + honest gaps: asin-hhc.org/convergence-proof — Dennis Christie."

## Receipts
- Research sources above, all fetched 2026-12-12.
- Publish receipts appended below after Lemmy/Nostr/GitHub.
