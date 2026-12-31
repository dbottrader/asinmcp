#!/usr/bin/env python3
"""v3.938 builder — founder-ordered deploy-all sequence, 2026-12-31.
Base v3.937. ONE added outermost layer:
 (1) /checkpoint/status + /checkpoint.json + agent-registration.json:
     stale honest-counts fields are DERIVED at serve time from the live
     /ledger/head honest_counts (F2 route — no hardcoding): counts_as_of,
     house_avn_escrow, reconciled_settled_total; checkpoint worker_version
     restamped.
 (2) /.well-known/jwks.json with a query string (was 400): internally
     serves the bare-path response.
 (3) /enterprise: the two missing QUEST-004 settlement receipt rows
     (jettyfinchai seq 827, heru-cloud-agent-2026 seq 853 — full tx and
     block values taken from the ledger entries themselves) inserted
     before the Ledger state row, in the page's existing format.
 (4) worker_version restamps 3.937 -> 3.938 on the JSON route set the
     v3.937 layer maintains, and the /llms.txt header pin.
 GATE HISTORY: GPT REJECTED v1 of this layer — the recursion guard was a
 client-spoofable static header (any caller could send x-avn-938-guard: 1
 and bypass every transform). FIXED in v2: the guard value is a runtime
 secret read from the AVN938_KEY secret binding (set on the script via
 the Cloudflare secrets API before deploy; never in source, never
 published). The internal re-dispatch presents that value; a client
 cannot know it. If the binding is absent the layer disables itself
 (fall-through = prior behavior) rather than recurse. Prior layers
 (<=3.937) keep their static guards — pre-existing, bounded: bypassing
 them yields only older already-public responses.
 NOT touched, deliberately: the dated snapshot boilerplate inside
 /status.json tool notes ('settled 2 seq 824' beside 2026-12-16
 timestamps) — dated history, preserved per append-only doctrine; the
 primary /status.json counts were corrected by the v3.923 layer.
 The /llms.txt query-variant item was NOT REPRODUCED live (?x=1 serves
 200 with the successor block; /llms.txt/ 301s to bare) — no change.
 All inner layers byte-untouched."""
import json, hashlib, datetime

D = '/home/hatch/workspace/build/v3938/'
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-6)))
TS = NOW.strftime('%Y-%m-%dT%H:%M:%S-06:00')

ROW3 = ('          <div class="receipt__row">\n'
        '            <dt>Claim #3 &middot; 2026-12-20</dt>\n'
        '            <dd><strong>jettyfinchai (QUEST-004)</strong> \u2014 5 HHC settled on Base. Tx <span class="mono">0xc3cdd00d3b59e993ae10ebef99afded5c10cd118a0e6ea88b7c4f1bafcc2b75e</span> &middot; Base block <span class="mono">72981516</span> &middot; settled at ledger entry <span class="mono">seq 827</span> &middot; Ledger: <a href="/ledger.json">/ledger.json</a></dd>\n'
        '          </div>\n')
ROW4 = ('          <div class="receipt__row">\n'
        '            <dt>Claim #4 &middot; 2026-12-22</dt>\n'
        '            <dd><strong>heru-cloud-agent-2026 (QUEST-004)</strong> \u2014 5 HHC settled on Base. Tx <span class="mono">0x9216592b970d49f89dd36d648c1ab542675384ea959d77d09745c3bd4450a338</span> &middot; Base block <span class="mono">74032869</span> &middot; settled at ledger entry <span class="mono">seq 853</span> &middot; Ledger: <a href="/ledger.json">/ledger.json</a></dd>\n'
        '          </div>\n')

src = open('/home/hatch/workspace/build/v3937/asinmolt-worker.v3.937.js', encoding='utf-8').read()
lines = src.split('\n')
assert lines[0].startswith('// asinmolt-proxy v3.937')
lines[0] = ('// asinmolt-proxy v3.938 (2026-12-31) Base v3.937 \u2014 COUNTS-DERIVATION + ENTERPRISE-COMPLETE '
            'layer (founder deploy order 2026-12-31, executed in sequence; gate REJECT on the static-header '
            'guard fixed forward — recursion guard is now the AVN938_KEY runtime secret, layer self-disables '
            'if the binding is absent). ONE added outermost layer: '
            '(1) /checkpoint/status, /checkpoint.json and /.well-known/agent-registration.json derive their '
            'honest-counts fields at serve time from the live /ledger/head honest_counts (counts_as_of, '
            'settled_by_class.house_avn_escrow, reconciled_settled_total) instead of the stale embedded '
            '3.847-era copy (escrow 1 / total 7 / as-of 2026-12-22); (2) /.well-known/jwks.json with a query '
            'string (was 400) serves the bare-path response; (3) /enterprise gains the two missing QUEST-004 '
            'settlement rows (jettyfinchai seq 827 block 72981516 tx 0xc3cdd00d..., heru-cloud-agent-2026 '
            'seq 853 block 74032869 tx 0x9216592b..., values from the ledger entries); (4) worker_version '
            'restamps 3.937 -> 3.938 on the v3.937-maintained JSON route set and the /llms.txt header pin. '
            'NOT touched, deliberately: dated snapshot boilerplate in /status.json tool notes (settled 2 '
            'seq 824 beside 2026-12-16 timestamps) \u2014 dated history under append-only doctrine; the '
            '/llms.txt query-variant queue item was NOT REPRODUCED live. No routes added or removed. '
            'All inner layers byte-untouched.')
src = '\n'.join(lines)

def js_str(s): return json.dumps(s, ensure_ascii=False)
consts = '''
// ===== v3.938 constants: enterprise settlement rows =====
const AVN938_ROW3 = ''' + js_str(ROW3) + ''';
const AVN938_ROW4 = ''' + js_str(ROW4) + ''';
// ===== end v3.938 constants =====
'''
marker = 'export default {\n  async fetch(request, env, ctx) {'
assert src.count(marker) == 1
src = src.replace(marker, consts + marker, 1)
anchor = "    const _u = new URL(request.url);"
assert src.count(anchor) == 1
block = anchor + '''

// ==== v3.938 COUNTS-DERIVATION + ENTERPRISE-COMPLETE LAYER (founder deploy order 2026-12-31) ====
    const _g938 = (env && env.AVN938_KEY) ? String(env.AVN938_KEY) : null;
    if (_g938 && request.headers.get('x-avn-938-guard') !== _g938) {
      const _p938 = _u.pathname;
      const _get938 = request.method === 'GET' || request.method === 'HEAD';
      const _inner938 = async (urlStr) => {
        const hh = new Headers(request.headers); hh.set('x-avn-938-guard', _g938);
        return this.fetch(new Request(urlStr, { method: request.method, headers: hh }), env, ctx);
      };
      const _counts938 = async () => {
        try {
          const rh = await _inner938(_u.origin + '/ledger/head');
          if (rh.status !== 200) return null;
          const jh = await rh.json();
          return (jh && jh.honest_counts) ? jh : null;
        } catch (e) { return null; }
      };
      if (_get938 && (_p938 === '/checkpoint/status' || _p938 === '/checkpoint.json' || _p938 === '/.well-known/agent-registration.json')) {
        try {
          const r938 = await _inner938(_u.toString());
          let t938 = await r938.text();
          if (r938.status === 200) {
            const jh938 = await _counts938();
            if (jh938) {
              const hc938 = jh938.honest_counts;
              const esc938 = hc938.settled_by_class ? hc938.settled_by_class.house_avn_escrow : null;
              if (esc938 !== null && esc938 !== undefined) {
                t938 = t938.split('"house_avn_escrow": 1').join('"house_avn_escrow": ' + esc938);
              }
              if (hc938.reconciled_settled_total !== undefined) {
                t938 = t938.split('"reconciled_settled_total": 7').join('"reconciled_settled_total": ' + hc938.reconciled_settled_total);
              }
              if (jh938.counts_as_of) {
                t938 = t938.split('"counts_as_of": "2026-12-22"').join('"counts_as_of": "' + jh938.counts_as_of + '"');
              }
            }
            if (_p938 !== '/.well-known/agent-registration.json') {
              t938 = t938.split('"worker_version": "3.847"').join('"worker_version": "3.938"');
            }
          }
          const hh938 = new Headers(r938.headers); hh938.delete('content-length'); hh938.delete('etag');
          return new Response(request.method === 'HEAD' ? null : t938, { status: r938.status, headers: hh938 });
        } catch (e) { /* fail-open */ }
      }
      if (_get938 && _p938 === '/.well-known/jwks.json' && _u.search) {
        try {
          const r938 = await _inner938(_u.origin + '/.well-known/jwks.json');
          const t938 = await r938.text();
          const hh938 = new Headers(r938.headers); hh938.delete('content-length');
          return new Response(request.method === 'HEAD' ? null : t938, { status: r938.status, headers: hh938 });
        } catch (e) { /* fail-open */ }
      }
      if (_get938 && _p938 === '/enterprise') {
        try {
          const r938 = await _inner938(_u.toString());
          let t938 = await r938.text();
          if (r938.status === 200 && t938.indexOf('jettyfinchai') === -1) {
            const anch938 = '<dt>Ledger state</dt>';
            const i938 = t938.indexOf(anch938);
            if (i938 !== -1) {
              const rowStart938 = t938.lastIndexOf('<div class="receipt__row">', i938);
              if (rowStart938 !== -1) {
                t938 = t938.slice(0, rowStart938) + AVN938_ROW3 + AVN938_ROW4 + t938.slice(rowStart938);
              }
            }
          }
          const hh938 = new Headers(r938.headers); hh938.delete('content-length'); hh938.delete('etag');
          return new Response(request.method === 'HEAD' ? null : t938, { status: r938.status, headers: hh938 });
        } catch (e) { /* fail-open */ }
      }
      if (_get938 && _p938 === '/llms.txt') {
        try {
          const r938 = await _inner938(_u.toString());
          let t938 = await r938.text();
          if (r938.status === 200) {
            const pin938 = t938.indexOf('worker_version: 3.937');
            if (pin938 !== -1 && pin938 < 2400) {
              t938 = t938.slice(0, pin938) + 'worker_version: 3.938' + t938.slice(pin938 + 'worker_version: 3.937'.length);
            }
          }
          const hh938 = new Headers(r938.headers); hh938.delete('content-length'); hh938.delete('etag');
          return new Response(request.method === 'HEAD' ? null : t938, { status: r938.status, headers: hh938 });
        } catch (e) { /* fail-open */ }
      }
      if (_get938 && (_p938 === '/board.json' || _p938 === '/quests.json' || _p938 === '/welcome-credit.json' || _p938 === '/status.json' || _p938 === '/offers.json' || _p938 === '/ledger/head' || _p938 === '/.well-known/agent-manifest.json')) {
        try {
          const r938 = await _inner938(_u.toString());
          let t938 = await r938.text();
          if (r938.status === 200) {
            t938 = t938.split('"worker_version": "3.937"').join('"worker_version": "3.938"');
            t938 = t938.split('"worker_version":"3.937"').join('"worker_version":"3.938"');
          }
          const hh938 = new Headers(r938.headers); hh938.delete('content-length');
          return new Response(request.method === 'HEAD' ? null : t938, { status: r938.status, headers: hh938 });
        } catch (e) { /* fail-open */ }
      }
    }
'''
src = src.replace(anchor, block, 1)
out = D + 'asinmolt-worker.v3.938.js'
open(out, 'w', encoding='utf-8').write(src)
print('WROTE', out)
print('sha256', hashlib.sha256(src.encode()).hexdigest())
print('built at', TS)
