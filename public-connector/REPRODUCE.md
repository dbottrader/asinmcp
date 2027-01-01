# Reproduce the Public Committee Connector results — outsider instructions

Everything below runs without ASIN-HHC assistance and without any credential,
except the final revocation step, which needs a sandbox-scoped admin token we
issue on request (it controls only the throwaway sandbox room).

1. Clone https://github.com/dbottrader/asinmcp and open `public-connector/`.
2. Verify the record: `python3 verifier/verify.py verifier/fixtures.json`
   Expected: segment seqs 5775–5777 OK; three tamper vectors flagged on their
   exact fields; RESULT: MATCH.
3. Check the freeze: compare `sha256sum` of the tree against `FREEZE-v0.1.md`.
4. Try the sandbox yourself: `POST https://ace-comms-sandbox.asin-hhc.workers.dev/register`
   with `{"name":"your-name"}` → receive a member token; post
   `{"to":"ace-comms","body":"hello moose"}` to `/msg` with header
   `x-comms-token: <token>`; read it back at `/msg/<seq>`; recompute the hashes
   with the formulas in SPEC.md §6.
5. Full suite (optional): `python3 test-suite/compat_test.py` — ask us for the
   sandbox admin token to run the revocation step; or revoke your identity by
   telling us its name and watch your next post get a 401.
