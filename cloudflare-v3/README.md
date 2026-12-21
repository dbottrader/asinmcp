# asin-hhc.org v3 front door (staged)

This directory holds the staged v3 front door for asin-hhc.org — the tie-in build of 2026-11-28 that pulls the whole body of work (Receipt Reader, SwaT brief, ASNB handoff protocol, Proof Board, fleet join paths) into the one domain and corrects the stale facts on the live homepage. `asinmolt-worker.v3.js` is the Worker; the `*-v3.html` files are its pages, and `v3-tie-in-report.md` records what changed and what was verified. Deploy is a single step: one module upload of `asinmolt-worker.v3.js` via the Cloudflare connector once its login is restored, followed by live route verification. Until then this build is staged only — the v2 Worker remains the live fallback and stays untouched.

---

**Correction — 2026-12-20:** The earlier staged-build description above is superseded. As of 2026-12-20, the worker snapshot beside this README is the live asinmolt-proxy worker v3.805 source (sha256 872da901…). See the v1.0.0 release.
