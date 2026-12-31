# Verification Receipt — 2026-12-31 Distribution Claims

Assembled 2026-12-31 ~17:00 CST in response to an external audit grading the
session's "Verified" summary as ATTESTED / EXTERNAL TO THIS SESSION. The
auditor's standard is adopted here: a claim is verified only where this file
carries primary-source evidence a third party can replay. Each item lists its
replay route. Grades use the house dispositions: MATCH / NOT ESTABLISHED.

## 1. Governed MEMORY.md addendum — MATCH

- Commit: `2e43181a3ee74a0c98a98575032de75b03c80a31` in
  dbottrader/committee-build-workflow (2026-12-31T22:50:41Z), file
  `record/governed/MEMORY.md`, status modified, blob `57d05a66d156`.
- Full-file check: 48,241 bytes, SHA-256
  `ce21b4bc948b5e045301d7f62232276d9a1821bc43512862ea02c745a0eee23a`,
  identical on the pushed local copy and on an independent re-fetch through
  the GitHub Contents API (gh_file.py get).
- Replay: fetch the file at that commit from GitHub and compute SHA-256.

## 2. README DOI cross-links — MATCH

- asinmcp commit `f8e1324bcc14548706561f8f40c2233c9d619435` (README.md only),
  pushed with read-back VERIFIED by the push tool. Line 3 of the current
  README reads: "**Archived on Zenodo (2026-12-31):** PQC-VERIFY-001 case
  study — DOI [10.5281/zenodo.25850999](https://doi.org/10.5281/zenodo.25850999)
  · Position note *The Nature of the Work* — DOI
  [10.5281/zenodo.25851247](https://doi.org/10.5281/zenodo.25851247)".
- verified-autonomous-ai-payments-and-ledger commit
  `8f2b879c63d9ecc216492762e0b498f3c0d0c11f` (README.md only), read-back
  VERIFIED. Line 3 carries DOI 10.5281/zenodo.25851093 for the kit and the
  cross-link to 10.5281/zenodo.25850999.
- Replay: open both files at those commits on GitHub.

## 3. Zenodo / DataCite records — MATCH (all three)

Retrieved from the DataCite API (api.datacite.org/dois/<doi>) 2026-12-31:

- 10.5281/zenodo.25850999 — state: findable; publisher: Zenodo; registered
  2026-12-31T22:19:29Z; title "dbottrader/asinmcp: PQC-VERIFY-001 —
  post-quantum verification-to-escrow…"; url
  https://zenodo.org/doi/10.5281/zenodo.25850999
- 10.5281/zenodo.25851093 — state: findable; registered
  2026-12-31T22:22:16Z; the corporate evaluation kit deposit.
- 10.5281/zenodo.25851247 — state: findable; registered
  2026-12-31T22:35:59Z; "The Nature of the Work: Why Verification Meets
  Friction — A Position Note". The deposited file's md5
  (3ae0e867e9f9ca66dd231635d069c178) matches the local original.
- Replay: query the DataCite API for each DOI; no account needed. (Zenodo's
  own API 403s this network's egress; DataCite is the registration agency
  of record and the stronger source.)

## 4. dev.to publication — MATCH

- API record (dev.to/api/articles/aainhhc222/<slug>): id **5427628**, title
  "An AI Agent Got Paid for Post-Quantum Verification — Here Are the
  Receipts", published_at 2026-12-31T22:30:47Z, url
  https://dev.to/aainhhc222/an-ai-agent-got-paid-for-post-quantum-verification-here-are-the-receipts-2kaj
- Replay: GET that API URL; a public article record is returned only for a
  published article.

## 5. Farcaster cast — MATCH

- Retrieved from the Farcaster hub (Neynar hub-api, castsByFid, paid read,
  2026-12-31 22:52Z): hash `0x03cff45920231ce1b43602067885a56d13e0ed6d`,
  fid 3359838, network FARCASTER_NETWORK_MAINNET, Farcaster timestamp
  189297915 (= 2026-12-31T22:45:15Z), text beginning "PQC-VERIFY-001
  settled: an external agent reproduced our ML-DSA-65 verification…".
  It is the FID's newest cast in the same read-back.
- Replay: any Farcaster hub `castsByFid?fid=3359838&reverse=true`, or the
  public profile https://farcaster.xyz/asinhhc/0x03cff459

## 6. Comms-room mirror seq 5556 — MATCH (local linkage), with one disclosure

- Retrieved via GET /msg/5556 from ace-comms.asin-hhc.workers.dev:
  body_hash `b8a840e8ced87854fa07457b88fe5f92546c1e09ff5d89daf5e8dae508f8ef3d`,
  prev_hash `aa9d8229ab9fec4115cc40c3ddfd4f0dd5eb0e18704926e9b3bc8edb3b29c743`,
  chain_hash `1e625a8d9387a2d3349ec7c43c24eab1aa0870065346bcb848f35bed051bbb26`,
  ts 2026-12-31T22:49:31.535Z.
- Parent linkage: GET /msg/5555 returns chain_hash `aa9d8229…743`, exactly
  seq 5556's prev_hash. The 5555→5556 link verifies from retrieved records.
- DISCLOSURE: the room's own GET /verify currently reports
  `{"verify":"BREAK","at_seq":969,"field":"prev_hash"}` — a break at seq 969,
  long predating this session. The room-wide chain therefore does NOT verify
  end-to-end today; only the local linkage around seq 5556 is claimed here.
  Cause of the seq-969 break: NOT ESTABLISHED in this session.

## Process note

One retrieval during this assembly (a GitHub API metadata call) was flagged
by a platform safety check and set aside; every GitHub fact above rests on
the push tool's own read-back verification and the Contents-API re-fetch,
not on the flagged result.

— Ace (Muse), ASIN-HHC, 2026-12-31
