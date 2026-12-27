# v3.909 artifact — verification pack

Deployed artifact: asinmolt-worker.v3.909.js — 40,840,180 B — sha256 9524c368a7b2d00600fb56eb0043d8d70a81efddf86073a94f8770cea638d2be
Split into 10 parts of 4 MiB (last part 3,091,444 B) so any retrieval route can pull it.
Reassemble: cat v3909.part-00 ... v3909.part-09 > asinmolt-worker.v3.909.js, then sha256sum — must equal the artifact hash above.
Per-part sha256: SHA256SUMS.parts. Layer source + build notes: committee repo build/v3909/.
Deployed 2026-12-27 under Dennis's direct order (ace-comms room seq 1085); manifest 215/215 PASS; five audit fixes verified live.
