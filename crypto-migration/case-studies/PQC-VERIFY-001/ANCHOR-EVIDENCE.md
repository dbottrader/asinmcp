# Anchor Evidence — Entry 13 Bitcoin Confirmation

## Claim

Governing anchor-log entry 13 (the seq-13 promotion manifest, manifest SHA-256 `083d6e8924ac2cc9e5ccaf1e3aba4ecfee0cf9549e931f2c62732435a83c3ef7`, entry hash `8fc2aa3cd31610e7f197f9bd83b98fef07b76e44dc6bb655169043b78716fb6e`) is **Bitcoin-CONFIRMED at block 982484** via OpenTimestamps.

## Evidence

- The upgraded proof file is published alongside this note: `head-entry13.txt.ots` (1,876 bytes). Before the 2026-12-31 upgrade it carried only pending calendar attestations (910 bytes); after `ots upgrade` it carries a `BitcoinBlockHeaderAttestation(982484)`, per `ots info`.
- The governing record's anchor head (`dbottrader/committee-build-workflow`, `build/hardening/anchor-head.json`, commit `f5bb02891a5d0c7eeb09fc8280ebeee5152a5266`) records, in its `ots.status` field only: "Entry 13 Bitcoin-CONFIRMED at block 982484 (head-entry13.txt.ots upgraded 2026-12-31, BitcoinBlockHeaderAttestation 982484). Entry 12 Bitcoin-CONFIRMED at block 981840." The file's pinned fields (`bundle_seq` 13, `count` 13, `head_hash`) are unchanged.
- The anchor chain replay for the log prints MATCH (13 rows, head `8fc2aa3cd31610e7f…`).
- The same updated anchor-head file is republished in this repository at `seq13/anchor-head.json`, superseding the promotion-time copy, which still read "pending" for entry 13.

## Reconciliation note

An external review (ChatGPT research dossier, 2026-12-31) graded this leg CONFLICTING RECORDS: this repository's `seq13/` copies still said entry 13 was pending, and no occurrence of `982484` existed in the repo. That was a stale-copy defect in this repository, not a failed anchor: the confirmation evidence lived in the governing record and the OTS proof file, neither of which had been republished here. Both are now published here (this note, the `.ots` file, and the updated `seq13/anchor-head.json`), and the records reconcile.

Anyone can verify independently: run `ots verify` / `ots info` on `head-entry13.txt.ots` against `head-entry13.txt` and a Bitcoin node or public OTS calendars, and check block 982484.
