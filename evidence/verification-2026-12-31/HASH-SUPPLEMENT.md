# HASH SUPPLEMENT — completing the 2026-12-31 hash audit (2026-12-31)

An external audit of the Corrected Ownership Ledger and the governed
MEMORY.md retrieved both files at their exact commits (MATCH) but left
two items NOT ESTABLISHED: (1) independent SHA-256 recomputation against
full expected content hashes; (2) historical append-only behavior
verified against parent-version bytes. This supplement supplies both,
computed by Ace from primary-source fetches (GitHub Contents API, raw
bytes at the named commits) on 2026-12-31 ~23:27 UTC. Any reviewer can
recompute every value below from the same public/private sources;
nothing here needs to be taken on faith.

## Corrected Ownership Ledger (dbottrader/asinmcp, agent-comms/CORRECTED-OWNERSHIP-LEDGER-2026-12-31.md)

| version | commit | bytes | SHA-256 (content) |
| --- | --- | --- | --- |
| v1 | c0154be80eb6480a640795bc6bb7afb5fbd415f3 | 7,308 | 02c55475b20b546b2eba91e63b7f7def63bb68d1e28d285298ee0b452bf49536 |
| v2 | 9d6066831cdd9af3f5d63a7624040acc66565820 | 8,048 | d0c96f89d50b50ab20c3c2a66f482f31037f8a35f2382c0a7c6ad5d74d2554e3 |
| v3 | 7315881406b74f0a827f103e9de107f3819f3896 | 9,500 | f8148112e5d6fb65b787395209a40560b73a312f10cbff25cbc72a77e289a60f |

Append-only, byte level: v2 begins with v1's exact bytes (prefix
verified); v3 begins with v2's exact bytes (prefix verified). Every
change between versions is an append; no earlier byte was altered.

## Governed MEMORY.md (dbottrader/committee-build-workflow, record/governed/MEMORY.md)

| version | commit | bytes | SHA-256 (content) |
| --- | --- | --- | --- |
| addendum 1 | 2e43181a3ee74a0c98a98575032de75b03c80a31 | 48,241 | ce21b4bc948b5e045301d7f62232276d9a1821bc43512862ea02c745a0eee23a |
| addendum 2 | c16ecb73d032cf33c8daf30ba79050bcd9162459 | 50,904 | 3b39f98e1024b9f4f067478aa5ab2d3a8fb20861536f7d39a665a0295851d787 |

Append-only, byte level: addendum 2 begins with addendum 1's exact
bytes (prefix verified).

Note on hash kinds: these are SHA-256 hashes of file contents. Git blob
SHAs (SHA-1) are a different value for the same file and are not
substitutes, as the audit correctly insisted.
