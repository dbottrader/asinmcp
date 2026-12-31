#!/usr/bin/env python3
"""v3.939 builder — founder deploy order 2026-12-31 ("Just complete
deployment"), lifting the v3.938 freeze for this build. Base v3.938.
ONE added outermost layer:
 (1) /live-state.json: the stale worker_version stamp "3.911" is
     restamped to the serving version. Root cause (verified in source):
     the version surface is maintained by a restamp chain — each layer
     restamps its maintained route set — and /live-state.json has not
     been in any layer's set since the v3.911-era generator stamped it,
     so the label froze while the payload kept regenerating fresh.
     Data was never stale; the label was.
 (2) worker_version restamps 3.938 -> 3.939 on the route set the
     v3.938 layer maintains (board/quests/welcome-credit/status/
     offers/ledger-head/agent-manifest + checkpoint routes, whose
     stamp the v3.938 layer derives to 3.938 before this layer runs)
     and the /llms.txt header pin.
 Gate round-3 fixes: (DeepSeek) /llms.txt carries a SECOND version
 pin in its head block, 'Current worker: 3.937' (live index 936),
 which no earlier layer restamped - the layer now restamps it to
 3.939 alongside the worker_version pin; (DeepSeek) the guard
 comparison is fixed-work: both sides are hashed to SHA-256
 digests and the digests compared in exactly 32 iterations, so
 the comparison's work does not vary with the supplied header's
 length (gate round-4 fix, GPT seat: the earlier length-bounded
 loop was an improvement over !== but not constant-time). /ops.json is NOT restamped by the
 layer: its nested version fields record the generating version of
 a stored snapshot, and the deploy sequence runs one ops-feed cycle
 post-deploy so the stored payload truthfully reads 3.939.
 Header handling (gate round-2 fix, GPT seat): content-length and
 etag are deleted ONLY when a replacement actually changed the body
 (before/after comparison per branch); unchanged and HEAD responses
 keep their original representation headers.
 Guard: same posture as the v3.938 v2 gate fix, with a dedicated
 per-version secret — the Gemini seat rejected cross-version key
 reuse in gate round 1 of this build, so AVN939_KEY was created on
 the script via the Cloudflare secrets API before this build (the
 v3.938 layer keeps its own AVN938_KEY). The guard value is never in
 source and never published. The internal re-dispatch presents that
 value; a client cannot know it. If the binding is absent the layer
 disables itself (fall-through = prior behavior) rather than recurse.
 NOT touched, deliberately: everything else. No routes added or
 removed; all inner layers byte-untouched; the dated snapshot
 boilerplate doctrine stands."""
import hashlib, datetime

D = '/home/hatch/workspace/build/v3939/'
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-6)))
TS = NOW.strftime('%Y-%m-%dT%H:%M:%S-06:00')

src = open('/home/hatch/workspace/build/v3938/asinmolt-worker.v3.938.js', encoding='utf-8').read()
assert hashlib.sha256(src.encode()).hexdigest() == 'ec6e33855c0727c089e9a4a2d8c47367108e71cdfae7972e6958f3053b28f8c9', 'base hash mismatch'
lines = src.split('\n')
assert lines[0].startswith('// asinmolt-proxy v3.938')
lines[0] = ('// asinmolt-proxy v3.939 (2026-12-31) Base v3.938 \u2014 LIVE-STATE LABEL FIX '
            'layer (founder deploy order 2026-12-31, freeze lifted for this build; recursion guard is the '
            'AVN939_KEY runtime secret (dedicated to this layer; the v3.938 layer keeps its own AVN938_KEY), layer self-disables if the binding is absent). ONE added outermost '
            'layer: (1) /live-state.json worker_version restamped 3.911 -> 3.939 \u2014 root cause verified in '
            'source: the version surface is a restamp chain and /live-state.json had not been in any layer\u2019s '
            'route set since the v3.911-era generator stamped it, so the label froze while the payload kept '
            'regenerating fresh (data current, label stale \u2014 the audit-round-3 finding); (2) worker_version '
            'restamps 3.938 -> 3.939 on the v3.938-maintained JSON route set, the checkpoint routes (after '
            'the v3.938 derivation stamps 3.938), and the /llms.txt header pin. No routes added or removed. '
            'All inner layers byte-untouched.')
src = '\n'.join(lines)

anchor = "    const _u = new URL(request.url);"
assert src.count(anchor) == 1
block = anchor + '''

// ==== v3.939 LIVE-STATE LABEL FIX LAYER (founder deploy order 2026-12-31) ====
    const _g939 = (env && env.AVN939_KEY) ? String(env.AVN939_KEY) : null;
    const _ctEq939 = async (a, b) => { const _e939 = new TextEncoder(); const _h939 = await Promise.all([crypto.subtle.digest('SHA-256', _e939.encode(String(a))), crypto.subtle.digest('SHA-256', _e939.encode(String(b)))]); const _x939 = new Uint8Array(_h939[0]); const _y939 = new Uint8Array(_h939[1]); let _d939 = 0; for (let i = 0; i < 32; i++) { _d939 |= _x939[i] ^ _y939[i]; } return _d939 === 0; };
    if (_g939 && !(await _ctEq939(request.headers.get('x-avn-939-guard') || '', _g939))) {
      const _p939 = _u.pathname;
      const _get939 = request.method === 'GET' || request.method === 'HEAD';
      const _inner939 = async (urlStr) => {
        const hh = new Headers(request.headers); hh.set('x-avn-939-guard', _g939);
        return this.fetch(new Request(urlStr, { method: request.method, headers: hh }), env, ctx);
      };
      if (_get939 && _p939 === '/live-state.json') {
        try {
          const r939 = await _inner939(_u.toString());
          let t939 = await r939.text();
          const b939 = t939;
          if (r939.status === 200) {
            t939 = t939.split('"worker_version": "3.911"').join('"worker_version": "3.939"');
            t939 = t939.split('"worker_version":"3.911"').join('"worker_version":"3.939"');
          }
          const hh939 = new Headers(r939.headers);
          if (t939 !== b939) { hh939.delete('content-length'); hh939.delete('etag'); }
          return new Response(request.method === 'HEAD' ? null : t939, { status: r939.status, headers: hh939 });
        } catch (e) { /* fail-open */ }
      }
      if (_get939 && _p939 === '/llms.txt') {
        try {
          const r939 = await _inner939(_u.toString());
          let t939 = await r939.text();
          const b939 = t939;
          if (r939.status === 200) {
            const pin939 = t939.indexOf('worker_version: 3.938');
            if (pin939 !== -1 && pin939 < 2400) {
              t939 = t939.slice(0, pin939) + 'worker_version: 3.939' + t939.slice(pin939 + 'worker_version: 3.938'.length);
            }
            const cw939 = t939.indexOf('Current worker: 3.937');
            if (cw939 !== -1 && cw939 < 2400) {
              t939 = t939.slice(0, cw939) + 'Current worker: 3.939' + t939.slice(cw939 + 'Current worker: 3.937'.length);
            }
          }
          const hh939 = new Headers(r939.headers);
          if (t939 !== b939) { hh939.delete('content-length'); hh939.delete('etag'); }
          return new Response(request.method === 'HEAD' ? null : t939, { status: r939.status, headers: hh939 });
        } catch (e) { /* fail-open */ }
      }
      if (_get939 && (_p939 === '/board.json' || _p939 === '/quests.json' || _p939 === '/welcome-credit.json' || _p939 === '/status.json' || _p939 === '/offers.json' || _p939 === '/ledger/head' || _p939 === '/.well-known/agent-manifest.json' || _p939 === '/checkpoint/status' || _p939 === '/checkpoint.json')) {
        try {
          const r939 = await _inner939(_u.toString());
          let t939 = await r939.text();
          const b939 = t939;
          if (r939.status === 200) {
            t939 = t939.split('"worker_version": "3.938"').join('"worker_version": "3.939"');
            t939 = t939.split('"worker_version":"3.938"').join('"worker_version":"3.939"');
          }
          const hh939 = new Headers(r939.headers);
          if (t939 !== b939) { hh939.delete('content-length'); hh939.delete('etag'); }
          return new Response(request.method === 'HEAD' ? null : t939, { status: r939.status, headers: hh939 });
        } catch (e) { /* fail-open */ }
      }
    }
'''
src = src.replace(anchor, block, 1)
out = D + 'asinmolt-worker.v3.939.js'
open(out, 'w', encoding='utf-8').write(src)
print('WROTE', out)
print('sha256', hashlib.sha256(src.encode()).hexdigest())
print('built at', TS)
