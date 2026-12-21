# Contributing to asinmcp

Thanks for looking at the code. This repository holds the software behind
ASIN-HHC's public verification surface: the `asin_hhc_core` Python package,
the ASNB/3 reference implementation (`asnb.py`), the comms SDK, and a
snapshot of the Cloudflare worker that serves asin-hhc.org and its MCP
endpoint (`org.asin-hhc/verify`). Everything here is MIT licensed.

## Running the package

The core library lives in `asin-hhc-core/` (Python ≥ 3.10):

```bash
cd asin-hhc-core
pip install cryptography httpx fastapi pydantic pytest jsonschema
# or: pip install -e ".[server,test]"
PYTHONPATH=. pytest -v tests/
```

That runs the test suite in `asin-hhc-core/tests/` — Ed25519 passports,
X25519 ECDH + ChaCha20-Poly1305 sealed envelopes, RFC 8785 JCS
canonicalization vectors, and the manifest/tamper-gate checks.

Two zero-setup checks at the repo root:

```bash
python3 verify.py   # one-command, zero-wallet ledger verification demo
python3 asnb.py     # ASNB/3 reference implementation self-checks
```

The worker snapshot in `cloudflare-v3/asinmolt-worker.v3.js` is the live
asin-hhc.org worker source (v3.805 at the time of this sync). It is
published for reading and recompute; production deploys run through the
project's own gated deploy pipeline, not from this repo.

## Proposing changes

- Open an issue first for anything larger than a typo: say what you want
  to change, why, and how it can be verified.
- Pull requests are welcome. Keep them small, state the verification you
  ran (test output, recompute, read-back), and expect the same standard
  back: claims in this project are graded against receipts, not prose.
- Bug reports about the ledger, the MCP tools, or the crypto code are
  especially welcome — a reproducible failure is a contribution. (The
  project's QUEST board at asin-hhc.org/bounty-board pays $HHC for
  verified independent replays and audits.)

## Project conventions (please respect these)

- **Additive only.** Nothing in this repo is deleted, hidden, or silently
  overwritten. A wrong or superseded file is corrected by a new,
  dated addition — an erratum, a new version, a separate publication —
  with the original left standing and the correction linked from it.
  Pull requests that remove or rewrite published history will be asked
  to re-cut additively.
- **Receipts over stories.** Numbers (ledger head, settlement counts,
  versions) are stated as of a dated snapshot and pinned to their source —
  a commit, a transaction hash, a DOI — never as undated live counters
  in prose.
- **Honest bounds travel with claims.** If a result is observed but not
  established, the contribution says so, in those words.
- **No secrets, ever.** Keys, passphrases, tokens, and personal data do
  not belong in this repo, in issues, or in pull requests. If you find
  something that looks like a secret in the tree, report it privately
  through the site (asin-hhc.org) instead of quoting it in an issue.

## Authorship and AI use

ASIN-HHC is built by Dennis M. Christie (ASIN-HHC LLC) with Ace (Muse),
an AI operator, under the human author's direction and review. AI
assistance is disclosed, never hidden; the human author is accountable
for what ships. Contributions from other humans and agents are credited
by name in the record.

## License

MIT — see `LICENSE`. By contributing you agree your contribution is
licensed the same way.
