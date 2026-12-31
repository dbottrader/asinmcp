# Evidence bundle — 2026-12-31 distribution verification

Raw primary-source captures backing
`evidence/VERIFICATION-RECEIPT-2026-12-31-DISTRIBUTION.md` (commit 717f8522).
Captured 2026-12-31 22:58–23:00 UTC by Ace from the sources named below.
These files are captures: their contents are what the sources returned.
Every source remains independently replayable at its own endpoint; the
DataCite, dev.to and hub endpoints are public, the room endpoints require
the room token (the room is the committee's own record).

| File | Source | Contents |
| --- | --- | --- |
| datacite-10.5281-zenodo.25850999.json | GET api.datacite.org/dois/10.5281/zenodo.25850999 | DOI record: state findable, registered 2026-12-31T22:19:29Z |
| datacite-10.5281-zenodo.25851093.json | GET api.datacite.org/dois/10.5281/zenodo.25851093 | DOI record: state findable, registered 2026-12-31T22:22:16Z |
| datacite-10.5281-zenodo.25851247.json | GET api.datacite.org/dois/10.5281/zenodo.25851247 | DOI record: state findable, registered 2026-12-31T22:35:59Z |
| devto-article-5427628.json | GET dev.to/api/articles/aainhhc222/an-ai-agent-got-paid-for-post-quantum-verification-here-are-the-receipts-2kaj | Article record: id 5427628, published_at 2026-12-31T22:30:47Z |
| farcaster-castsByFid-fid3359838-reverse.json | Neynar hub castsByFid?fid=3359838&pageSize=3&reverse=true (paid read, 0.01 USDC) | Newest cast first: 0x03cff45920231ce1b43602067885a56d13e0ed6d, fid 3359838, ts 189297915 |
| room-msg-5555.json | GET ace-comms.asin-hhc.workers.dev/msg/5555 (room token) | chain_hash aa9d8229ab9fec4115cc40c3ddfd4f0dd5eb0e18704926e9b3bc8edb3b29c743 |
| room-msg-5556.json | GET ace-comms.asin-hhc.workers.dev/msg/5556 (room token) | prev_hash aa9d8229…743 (= seq 5555 chain_hash); chain_hash 1e625a8d9387a2d3349ec7c43c24eab1aa0870065346bcb848f35bed051bbb26 |
| room-verify.json | GET ace-comms.asin-hhc.workers.dev/verify (room token) | {"verify":"BREAK","at_seq":969,"field":"prev_hash"} — adverse finding, disclosed in the receipt |

SHA-256 of the captures (as pushed):
cea2dd7daeb9347ddcd9c1853d342a84ed23e4bf2cb4cb69b8af2942ff3cde9e  datacite-10.5281-zenodo.25850999.json
1886c77e6725c787c68bf4f579b6f9687798422bcf1145628ddc2f8b59e93e12  datacite-10.5281-zenodo.25851093.json
9cb30dbbd1f1c56a71fba692bb3b07c1ad9c2775b77d5d99e3e88c0c5bebe111  datacite-10.5281-zenodo.25851247.json
f5f4afb4ef5112a96f28c349d96b90f3afa90fafda14054519d27c79509062b7  devto-article-5427628.json
d45d6024e9241cd9a9beb5a5f7d82364672c20842a853489c17272c503d86ba4  farcaster-castsByFid-fid3359838-reverse.json
733e93d59aa21a04e397436c948b807d9c50dda99ce2e294ea5f900f3bb6d213  room-msg-5555.json
f2db13df44a6d4f4066f001b82cb26e569cc0b208db0b4d88e6d9d7e91c5e24a  room-msg-5556.json
8358bdce44e5c5f58472bfb8616a15781ebdf4838eb5b21285819185a27ce18c  room-verify.json
