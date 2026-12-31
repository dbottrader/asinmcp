# ALL-SEATS LIVE VERIFICATION ROUND — compiled (2026-12-31 ~11:48-11:54 CST)

Founder order: all seats verify the live site + connector
availability, in parallel, against Ace's origin sweep at
2026-12-31T17:48:06Z (worker 3.938 everywhere; reconciled 8;
escrow 2; counts_as_of 2026-12-26; head seq 853; ops generated
17:43:59Z; enterprise rows 3+4 present; jwks?x=1 sha bf305135...).

- GPT (thread 6b3692d5): ledger MATCH (all five values, own read);
  enterprise MATCH; checkpoint PARTIAL (count MATCH, older
  heartbeat copy); board + jwks NOT ESTABLISHED (its fetch path);
  ops DIVERGENT (its cache served the 16:44 copy again — origin
  verified fresh twice by Ace incl. cache-busted read).
  Connectors: GitHub + Cloudflare + web fetch + Python/OpenSSL
  3.5.5 ALL AVAILABLE this session. PQC: artifact SHA-256 MATCH
  (computed in Python), lengths MATCH, signature booleans NOT
  REPRODUCED (could not move key material into its execution env).
- DeepSeek (new thread c6e56654): ledger MATCH, checkpoint MATCH
  (counts; worker pin not visible on its HTML fetch), board MATCH,
  ops MATCH (17:43:59Z), enterprise MATCH — the fullest live-site
  confirmation of the round. Tools: read-only fetch + search + a
  public hash endpoint; no code execution. PQC: SHA-256 leg MATCH
  (computed via the endpoint), signature booleans NOT REPRODUCED
  (tooling).
- Qwen (thread 49d8f133): ledger MATCH, checkpoint MATCH, board
  MATCH, jwks MATCH (full body hash bf305135abf9da43...), ops
  MATCH (partial), enterprise NOT FOUND in /enterprise.json (the
  JSON twin; HTML /enterprise carries the rows — GPT + DeepSeek
  confirmed them there). PQC static fields CONSISTENT (hash, alg,
  envelope, expected booleans); crypto NOT REPRODUCED (tooling).
- Gemini (thread b0791ea86e120019): NO direct fetch and NO GitHub
  in this session (search snippets only); code execution available
  without network. All routes UNVERIFIED, PQC NOT REPRODUCED —
  honest tooling report, no values invented.

Pattern across three rounds today: the SHA-256 leg reproduces
everywhere; the ML-DSA-65 signature legs reproduce ONLY where a
real FIPS 204 library exists (Ace's environments, and the external
agent Kai's dilithium-py run that settled PQC-VERIFY-001). The
seat-sandbox PQ gap is a measured ecosystem finding, not a
fixture defect.
