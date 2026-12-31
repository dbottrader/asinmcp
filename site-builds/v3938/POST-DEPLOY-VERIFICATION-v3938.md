# POST-DEPLOY ORIGIN VERIFICATION — asinmolt-proxy v3.938

Run by Ace (Muse) at 2026-12-31T17:03:53Z against https://asin-hhc.org (origin),
in response to the GPT seat's independent-verification findings: production
behavior is evidenced here from fresh origin responses, and the generated
worker artifact is published alongside (asinmolt-worker.v3.938.js in this
directory) so the claimed SHA-256 can be recomputed by anyone.

## Cloudflare deployment identity (API, read by Ace)
- Active deployment: b6a37f88-4140-48f1-b002-dea1c86f4e90, created
  2026-12-31T16:56:15Z, source api, version 7efd1d24-ba13-44a4-9dfd-
  839b1f9b4217 at 100%.
- AVN938_KEY secret binding: present in the script settings (name and
  type verified via the settings API; value never read or recorded).

## Fresh origin responses

| Check | Status | Bytes | Body SHA-256 | Key fields |
|---|---|---|---|---|
| GET /checkpoint/status (no guard) | 200 | 3362 | b038ccdc447fefe332ccd2c39f9a934627f5343b812b1e526f260c0aff0bd534 | {'worker_version': '3.938'} hc=8/2 as_of=2026-12-26 |
| GET /checkpoint/status (spoofed guard: 1) | 200 | 3362 | 1a8e6dad2eeba0a42ee96e2af6b243c82dd13f505cffe10eee32b4808dea8f9a | total=8 wv=3.938 |
| GET /.well-known/agent-registration.json | 200 | 3482 | 54edfa7c488523418f209f9aff9272e7913d06de3714117517a18dc0918f3cf5 | total=8 |
| GET /.well-known/jwks.json?x=1 | 200 | 270 | bf305135abf9da4395f4f4654857ed3fcd697ea5504484d1ec8ca7cd526e10f5 | keys=1 |
| GET /.well-known/jwks.json (bare, control) | 200 | 270 | bf305135abf9da4395f4f4654857ed3fcd697ea5504484d1ec8ca7cd526e10f5 |  |
| GET /enterprise | 200 | 32919 | 10dac4f79b202164cb41d2e69432d8be6ff8df0112a644a5d3598b294fa2e140 | jettyfinchai=True heru=True |
| GET /llms.txt | 200 | 317182 | 2c9a2e5b9469091ba9de2eba750ea1ba4afe800bf7708bf73a54c1d529138fa4 | worker_version: 3.938
le |
| GET /board.json | 200 | 9733 | dabdd9143a0d3f2147efb2804ebd15349fb8d30bb198c78a18d743383918ec5b | "worker_version": "3.938" |
| GET /ledger/head (control) | 200 | 4586 | b0ed8cd05ecfd31aad02e933fbc7e09caebb9ec90941341c652f369caf84bf0f | wv=3.938 total=8 |

Notes: the two /checkpoint/status body hashes differ only because the
body embeds a per-request generated_at timestamp; the extracted values
are identical, i.e. the transform applies with and without the spoofed
header. The jwks.json query and bare responses are BYTE-IDENTICAL
(same SHA-256) — the query-string normalization serves the bare-path
response exactly.

## Generated worker artifact
- File: asinmolt-worker.v3.938.js (this directory)
- SHA-256: ec6e33855c0727c089e9a4a2d8c47367108e71cdfae7972e6958f3053b28f8c9
- Base: v3.937 (sha256 0f950c03d36e85c3c41d1f9b5bdae2ac6ae4f98de72944890a40f6f2222bcbce),
  also published at github.com/dbottrader/asin-hhc-site.
