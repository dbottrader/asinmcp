# OPS-INGEST FIX — shipped in the sender, not the worker (2026-12-31)

## Symptom (verified, repeated)
ops-feed.py cycles at 17:14Z, 17:16Z, 17:37Z reported
`ingest FAILED: RemoteDisconnected — Remote end closed connection
without response`, while the write LANDED every time (the served
/ops.json generated_at advanced on each attempt). A monitor that
cries failure on success will hide a real failure someday.

## Diagnosis (evidence, in order)
- Unauthenticated POST /ops-ingest: clean 401 (route alive).
- Authenticated manual POSTs of the identical bytes (tiny payload
  and the full 29,684 B feed): 200 {ok:true, stored_bytes} both.
- Full script cycles: intermittent RemoteDisconnected, write lands.
- The worker's ingest handler is short (auth -> parse -> store put
  -> small JSON return) and demonstrably executes to completion.
Conclusion: the failure sits in the send/response path of the
script cycle (response lost after the write commits), NOT in the
worker handler. A worker patch would have been speculative.

## Fix (deployed 2026-12-31 ~11:40 CST, founder order: deploy)
~/workspace/tools/ops-feed.py ingest step rewritten:
1. POST once; a direct 200 stands as before.
2. On a transport exception, wait 2s and READ BACK the served
   /ops.json (cache-busted): if generated_at AND byte length match
   what was sent, report `ingest: 200 (response lost; verified by
   read-back)`.
3. Otherwise retry the POST once, read back again, and only then
   report FAILED.
HTTPError (a real server refusal, e.g. 401/413) still fails
immediately — read-back never papers over a refusal.
Output contract preserved: success lines still begin "ingest: 200".

## Live verification
First cycle on the patched script: sections ok True,
`ingest: 200 {ok:true, stored_bytes:29685}` — direct success.
The read-back branch is exercised the first cycle a response
drops; it fails safe (any mismatch or read error falls through
to retry, then to an honest FAILED).

## Numbering note
No worker version was burned on this: asinmolt-proxy remains
v3.938. "v3.939" survives only as the (now-closed) gate-thread
title at the GPT seat. If a worker-side change is ever warranted
by new evidence, it takes the next number then.
