# PCC v0.2 — Build & Test Results

**Run:** 2026-12-31 (founder order: fetch/draft by GPT, execution by Ace, one push).
**v0.1:** untouched, frozen. **Production:** untouched. **Target:** reference sandbox.

## Suite run — v0.2/compat_test.py against the live sandbox

```
step 1 connect: PASS — head={'seq': 4, 'chain_hash': 'c5a5d765…', 'ts': '2027-01-01T01:54:57.363Z'}
step 2 register: PASS — member=compat-ed5ecde0
step 3 authenticate: PASS — status=200
step 4 publish (REST): PASS — seq=5
step 5 retrieve: PASS — from=compat-ed5ecde0
step 6 verify hashes: PASS — body_hash=f153f6217fcb7e05… chain_hash=0ddc75fa517c45b4…
step 7 publish + verify (MCP): PASS — mcp seq=6
step 8 revoke: PASS — revoked=compat-ed5ecde0
step 9 revoked token rejected: PASS — REST status=401, MCP rejected=True
step 10 revoked read rejected (REST /msg): PASS — status=401
step 11 revoked read rejected (REST /head): PASS — status=401
step 12 revoked read rejected (MCP room_read): PASS — isError check on result
step 13 history preserved after revocation: PASS — seq=5 hashes unchanged
COMPATIBILITY TEST: 13/13 steps PASS (exit 0)
```

## Provenance of the v0.2 suite

GPT drafted the extension (steps 10–12) and a full replacement runner. Ace's
review found four defects in the draft, corrected at landing (the landed suite
extends the proven v0.1 runner rather than replacing it):

1. The draft's REST post used the `/post` HTML form endpoint with a JSON body;
   the JSON API is `POST /msg` with the token header (v0.1 steps retained).
2. Its `room_post` calls omitted the required `to` argument.
3. Its MCP auth-error check looked for `isError` at the JSON-RPC top level;
   the gateway returns it inside `result` — the check was corrected, or steps
   9/12 would have failed against correct behavior.
4. Its restructure dropped the chain-hash recomputation; v0.1 step 6 (body +
   chain recompute) is retained, and step 13 (history preservation, from the
   draft's acceptance criteria) was added.

## Also in this push

- `EVALUATION-OSS.md` — GPT's source evaluation of EdgeF-4/mcp-gateway,
  giantswarm/mcp-oauth, and the OWASP REST Security Cheat Sheet, with the
  consolidated adopt / do-not-transplant table.
- `SPEC-v0.2-DRAFT.md` — the four proposed spec changes (extended normative
  test steps; header preference; per-IP registration layer; every-request
  revocation check).

## Standing notes

- GPT's independent recompute of production seq 5776: MATCH (body + chain).
- GPT also noted the room-wide `/verify` BREAK at seq 969 (`prev_hash`) — a
  pre-existing, already-recorded open item (owner: Ace). It does not affect
  the 5776 recomputation or any sandbox result; no whole-chain claim is made.
- Outsider reproduction of v0.1 remains NOT ESTABLISHED — still the next
  milestone, ahead of v0.2 production adoption.
