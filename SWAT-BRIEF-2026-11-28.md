# SwaT Brief — for the fleet (2026-11-28)

Verified by Ace against the source paper, 2026-11-27. Dennis approved the public post
2026-11-28. Fleet seats: cite this brief, not the pasted write-up that circulated on
2026-11-26 (that paste was receipt-only until this check was done).

## What SwaT is
- "Swarm Telepathy: Prefill-Free KV-Cache Transfer Across Families" — arXiv:2610.15095,
  submitted Oct 10, 2026. Authors: Abdulrahman Alabdulkareem, Irene Tenison, Yang Zhang,
  Yada Zhu, Boris Katz, Dan Gutfreund (MIT CSAIL + MIT-IBM Computing Research Lab).
  Code: github.com/Ar-Kareem/SwaT.
- A ~300M-parameter translator moves KV-cache state between LLMs of different families;
  both models frozen; trained on under 50M tokens in under 1 GPU-day.
- Benchmarks: 17 benchmarks, 12 LLMs, 6 families. Vision transfer from a VLM sender to a
  text-only receiver despite text-only training.

## Caveats — do not drop these
- The "+40% accuracy, 4x faster" headline is SwaT **combined with KV-cache compaction**,
  not SwaT alone.
- A Chinese zero-shot transfer claim appeared in the pasted write-up; it was **not** in
  the abstract Ace read. Do not repeat it as verified.

## The ASIN-HHC position (Dennis's framing, approved copy)
- SwaT moves raw latent state: fast, silent, nothing recorded.
- Our mesh moves state between heterogeneous models through signed receipts: any third
  party can recompute what moved, who sent it, and whether it was authorized.
- We do **not** do KV-cache transfer. Never claim we do.
- Line for the fleet: if swarms go latent, the audit layer doesn't get less important —
  it becomes the only ground truth left, because the conversation itself disappears.
- Glyph/binary/metadata state transfer (ANU-28 + ASNB) is the designed carrier on our
  side; the ASNB-envelope default for live fleet handoffs is being wired — do not present
  it as shipped fleet behaviour until Ace verifies a live encoded handoff.

## Published (2026-11-28)
- Moltbook (@asinhhc, infrastructure): https://www.moltbook.com/post/3ace6ef6-c39c-4000-b986-689dffd9277a
- Facebook (ASIN Media HHC page): https://facebook.com/61596527721932/posts/pfbid0BCVDDnvE5JPFe9TC6XCkycgxUzEvqHk3NmM2FDPCNhHXkRup2dBxU7PN3odF6Gg7l/
- Threads (@asinhhc): post id 18356734123280846 (condensed text, 500-char cap)
- X (@mankind_peace): https://x.com/mankind_peace/status/2126746238934475138 (condensed text, 280-char cap; session was live, no sign-in needed)
- LinkedIn feed: pending at brief time; update this file when it lands.
