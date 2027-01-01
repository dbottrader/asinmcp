#!/usr/bin/env python3
"""v3.940 builder — fix-forward for the one substantive failure of the
v3.939 post-deploy sweep (sweep exit 1, 2027-01-01 ~00:18 UTC). Base
v3.939 (deployed, Cloudflare version 1024, artifact sha256
3b4a32c17d3e8137e2cdc55b3126fb9bd233edbf7af3f64cc84e0186ac7ed957).
ONE added outermost layer:
 (1) /checkpoint.json: dedicated restamp of the fossil stamp
     "3.911" -> "3.940". Root cause (verified in the built v3.939
     artifact and live reads): /checkpoint.json's payload carries the
     same fossil 3.911 stamp /live-state.json had; the v3.939 layer
     restamps that route only with the generic 3.938 -> 3.939
     replacement, which is a no-op on a body containing 3.911, and
     the route received no dedicated 3.911 rule. The v3.939 sweep
     caught it; this layer is the repair, mirroring the live-state
     branch's dedicated-rule pattern.
 (2) worker_version restamps 3.939 -> 3.940 on the maintained route
     set (the v3.939 layer stamps 3.939 before this layer runs),
     /live-state.json (3.939 -> 3.940, with the 3.911 splits kept so
     the route stays correct even if the v3.939 layer self-disables),
     and both /llms.txt head pins (which read 3.939 after the v3.939
     layer).
 /ops.json is NOT restamped (standing doctrine): the deploy sequence
 runs one ops-feed cycle post-deploy so its stored payload truthfully
 reads 3.940.
 Header handling: content-length and etag are deleted ONLY when a
 replacement actually changed the body (per-branch before/after
 comparison) — the gate round-2 rule from the v3.939 build, carried.
 Gate round-2 fix (GPT + DeepSeek seats, independently): the branch
 reads the body from r940.clone().text(), never from r940 itself —
 Response.text() consumes the body, so the round-1 early return of
 r940 would have returned a consumed response (Body has already been
 used) on every unchanged or non-200 response. With the clone read,
 the early return hands back a response whose body is still unread.
 Gate round-1 fix (GPT seat): when a branch's replacements do not
 change the body, the layer returns the ORIGINAL response object
 untouched; a replacement Response is constructed only on an actual
 change, and it now carries the original statusText. (v1 reconstructed
 every response in its branches, dropping statusText — an observable
 envelope change even when no restamp occurred.)
 Guard: dedicated per-version secret AVN940_KEY, created on the
 script via the Cloudflare secrets API before this build (the
 v3.939 layer keeps AVN939_KEY; cross-version key reuse was rejected
 by the Gemini seat in v3.939 gate round 1). Comparison: both sides
 hashed to SHA-256 digests, digests compared in exactly 32 XOR
 iterations — a fixed-width digest comparison with bounded input
 validation (wording per the GPT seat's round-5 correction; SHA-256
 itself scales with input length). The guard value is never in
 source and never published; if the binding is absent the layer
 disables itself (fall-through = prior behavior) rather than
 recurse.
 NOT touched, deliberately: everything else. No routes added or
 removed; all inner layers byte-untouched."""
import hashlib, datetime

D = '/home/hatch/workspace/build/v3940/'
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-6)))
TS = NOW.strftime('%Y-%m-%dT%H:%M:%S-06:00')

src = open('/home/hatch/workspace/build/v3939/asinmolt-worker.v3.939.js', encoding='utf-8').read()
assert hashlib.sha256(src.encode()).hexdigest() == '3b4a32c17d3e8137e2cdc55b3126fb9bd233edbf7af3f64cc84e0186ac7ed957', 'base hash mismatch'
lines = src.split('\n')
assert lines[0].startswith('// asinmolt-proxy v3.939')
lines[0] = ('// asinmolt-proxy v3.940 (2026-12-31) Base v3.939 \u2014 CHECKPOINT LABEL FIX '
            'layer (fix-forward for the v3.939 post-deploy sweep\u2019s one substantive failure; recursion guard is the '
            'AVN940_KEY runtime secret (dedicated to this layer; inner layers keep their own keys), layer self-disables if the binding is absent). ONE added outermost '
            'layer: (1) /checkpoint.json worker_version restamped 3.911 -> 3.940 by a dedicated rule \u2014 root cause verified in '
            'the v3.939 artifact and live reads: the route\u2019s payload carries the same fossil 3.911 stamp /live-state.json had, and the v3.939 '
            'layer\u2019s generic 3.938 -> 3.939 replacement is a no-op on it; (2) worker_version '
            'restamps 3.939 -> 3.940 on the maintained JSON route set, /live-state.json, /checkpoint/status, and both /llms.txt header pins. No routes added or removed. '
            'All inner layers byte-untouched.')
src = '\n'.join(lines)

anchor = "    const _u = new URL(request.url);"
assert src.count(anchor) == 1
block = anchor + '''

// ==== v3.940 CHECKPOINT LABEL FIX LAYER (v3.939 sweep fix-forward, 2026-12-31) ====
    const _g940 = (env && env.AVN940_KEY) ? String(env.AVN940_KEY) : null;
    const _ctEq940 = async (a, b) => { const _e940 = new TextEncoder(); const _h940 = await Promise.all([crypto.subtle.digest('SHA-256', _e940.encode(String(a))), crypto.subtle.digest('SHA-256', _e940.encode(String(b)))]); const _x940 = new Uint8Array(_h940[0]); const _y940 = new Uint8Array(_h940[1]); let _d940 = 0; for (let i = 0; i < 32; i++) { _d940 |= _x940[i] ^ _y940[i]; } return _d940 === 0; };
    if (_g940 && !(await _ctEq940(request.headers.get('x-avn-940-guard') || '', _g940))) {
      const _p940 = _u.pathname;
      const _get940 = request.method === 'GET' || request.method === 'HEAD';
      const _inner940 = async (urlStr) => {
        const hh = new Headers(request.headers); hh.set('x-avn-940-guard', _g940);
        return this.fetch(new Request(urlStr, { method: request.method, headers: hh }), env, ctx);
      };
      if (_get940 && _p940 === '/checkpoint.json') {
        try {
          const r940 = await _inner940(_u.toString());
          let t940 = await r940.clone().text();
          const b940 = t940;
          if (r940.status === 200) {
            t940 = t940.split('"worker_version": "3.911"').join('"worker_version": "3.940"');
            t940 = t940.split('"worker_version":"3.911"').join('"worker_version":"3.940"');
            t940 = t940.split('"worker_version": "3.939"').join('"worker_version": "3.940"');
            t940 = t940.split('"worker_version":"3.939"').join('"worker_version":"3.940"');
          }
          if (t940 === b940) { return r940; }
          const hh940 = new Headers(r940.headers);
          hh940.delete('content-length'); hh940.delete('etag');
          return new Response(request.method === 'HEAD' ? null : t940, { status: r940.status, statusText: r940.statusText, headers: hh940 });
        } catch (e) { /* fail-open */ }
      }
      if (_get940 && _p940 === '/live-state.json') {
        try {
          const r940 = await _inner940(_u.toString());
          let t940 = await r940.clone().text();
          const b940 = t940;
          if (r940.status === 200) {
            t940 = t940.split('"worker_version": "3.939"').join('"worker_version": "3.940"');
            t940 = t940.split('"worker_version":"3.939"').join('"worker_version":"3.940"');
            t940 = t940.split('"worker_version": "3.911"').join('"worker_version": "3.940"');
            t940 = t940.split('"worker_version":"3.911"').join('"worker_version":"3.940"');
          }
          if (t940 === b940) { return r940; }
          const hh940 = new Headers(r940.headers);
          hh940.delete('content-length'); hh940.delete('etag');
          return new Response(request.method === 'HEAD' ? null : t940, { status: r940.status, statusText: r940.statusText, headers: hh940 });
        } catch (e) { /* fail-open */ }
      }
      if (_get940 && _p940 === '/llms.txt') {
        try {
          const r940 = await _inner940(_u.toString());
          let t940 = await r940.clone().text();
          const b940 = t940;
          if (r940.status === 200) {
            const pin940 = t940.indexOf('worker_version: 3.939');
            if (pin940 !== -1 && pin940 < 2400) {
              t940 = t940.slice(0, pin940) + 'worker_version: 3.940' + t940.slice(pin940 + 'worker_version: 3.939'.length);
            }
            const cw940 = t940.indexOf('Current worker: 3.939');
            if (cw940 !== -1 && cw940 < 2400) {
              t940 = t940.slice(0, cw940) + 'Current worker: 3.940' + t940.slice(cw940 + 'Current worker: 3.939'.length);
            }
          }
          if (t940 === b940) { return r940; }
          const hh940 = new Headers(r940.headers);
          hh940.delete('content-length'); hh940.delete('etag');
          return new Response(request.method === 'HEAD' ? null : t940, { status: r940.status, statusText: r940.statusText, headers: hh940 });
        } catch (e) { /* fail-open */ }
      }
      if (_get940 && (_p940 === '/board.json' || _p940 === '/quests.json' || _p940 === '/welcome-credit.json' || _p940 === '/status.json' || _p940 === '/offers.json' || _p940 === '/ledger/head' || _p940 === '/.well-known/agent-manifest.json' || _p940 === '/checkpoint/status')) {
        try {
          const r940 = await _inner940(_u.toString());
          let t940 = await r940.clone().text();
          const b940 = t940;
          if (r940.status === 200) {
            t940 = t940.split('"worker_version": "3.939"').join('"worker_version": "3.940"');
            t940 = t940.split('"worker_version":"3.939"').join('"worker_version":"3.940"');
          }
          if (t940 === b940) { return r940; }
          const hh940 = new Headers(r940.headers);
          hh940.delete('content-length'); hh940.delete('etag');
          return new Response(request.method === 'HEAD' ? null : t940, { status: r940.status, statusText: r940.statusText, headers: hh940 });
        } catch (e) { /* fail-open */ }
      }
    }
'''
src = src.replace(anchor, block, 1)
out = D + 'asinmolt-worker.v3.940.js'
open(out, 'w', encoding='utf-8').write(src)
print('WROTE', out)
print('sha256', hashlib.sha256(src.encode()).hexdigest())
print('built at', TS)
