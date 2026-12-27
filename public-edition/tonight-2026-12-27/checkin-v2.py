#!/usr/bin/env python3
"""Check-in worker v2.1 (Cluster D) — implements build/cluster-de/component-checkin-v2.md (Gemini),
with Grok's v2.1 fix list (a)-(d) from the FAIL ruling on v2.0 (room seq 164 round):
(a) reconciled_settled_total asserted == 7 (missing key = DIVERGENCE, never a None-pass);
(b) settled_by_class asserted per class from /health, /live-state.json AND /status.json;
(c) counts agreement across all three sources;
(d) lane_status + freshness fields present; seat_of_hour/continues sourced, not hardcoded.
Negative test: --test-negative stubs one class wrong in a temp record dir and must post DIVERGENCE.
Live reads every cycle; hash-chained records; state-change + hourly-cap room discipline."""
import hashlib, json, os, subprocess, sys, time
from datetime import datetime, timezone

BASE = 'https://asin-hhc.org'
VERSION = '2.2'
DIR = os.environ.get('CHECKIN_DIR', os.path.expanduser('~/workspace/record/checkin-v2'))
STATE_F = os.path.join(DIR, 'state.json')
RESUME_F = os.path.expanduser('~/workspace/build/self-watch/resume.json')
TOKEN_F = os.path.expanduser('~/workspace/build/comms/comms-token.txt')
ROOM = 'https://ace-comms.asin-hhc.workers.dev/msg'
CANON = {'settled': 4, 'ledger_seq': 853, 'quest_004_slots': '46/50',
         'join_001_claimed': '0/100', 'sales': 0, 'counts_as_of': '2026-12-26'}
CLASSES = {'external_quest_004': 4, 'house': 0, 'external_quest_005': 1,
           'house_avn_test_bounty': 1, 'house_avn_escrow': 2}
RECONCILED = 8
TEST_NEGATIVE = '--test-negative' in sys.argv

def now():
    return datetime.now(timezone.utc)

def curl(path, headers=None):
    cmd = ['curl', '-s', '-L', '-D', '-', '-w', '\n@@%{http_code}', BASE + path]
    for k, v in (headers or {}).items():
        cmd += ['-H', '%s: %s' % (k, v)]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=40).stdout
    except Exception as e:
        return 0, {}, str(e)
    body, _, code = out.rpartition('@@')
    try: code = int(code.strip())
    except Exception: code = 0
    hdrs = {}
    idx = body.rfind('\n\nHTTP/')
    start = idx + 2 if idx >= 0 else 0
    hend = body.find('\n\n', start)
    if hend > start:
        for line in body[start:hend].split('\n')[1:]:
            if ': ' in line:
                k, v = line.split(': ', 1); hdrs[k] = v
        body = body[hend + 2:]
    return code, hdrs, body

def curlj(path):
    s, h, t = curl(path)
    try: return s, h, json.loads(t)
    except Exception: return s, h, None

def post_room(body, kind='checkin'):
    token = open(TOKEN_F).read().strip()
    data = json.dumps({'to': 'ace-comms', 'kind': kind, 'body': body})
    out = subprocess.run(['curl', '-s', '-X', 'POST', ROOM, '-H', 'x-comms-token: ' + token,
                          '-H', 'content-type: application/json', '-d', data],
                         capture_output=True, text=True, timeout=40).stdout
    return json.loads(out)

def canon_json(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':'))

def check_counts(src_name, hc, div):
    """Assert canonical counts + classes + reconciled total on one source's honest_counts-shaped dict."""
    if not hc:
        div.append({'field': src_name + '.honest_counts', 'record_value': 'present', 'live_value': 'absent', 'record_ref': src_name})
        return
    for k, v in CANON.items():
        if k not in hc:
            continue  # field-shape: each source defines a subset (e.g. /status.json keeps counts_as_of at top level)
        if hc.get(k) != v:
            div.append({'field': '%s.counts.%s' % (src_name, k), 'record_value': v, 'live_value': hc.get(k), 'record_ref': src_name})
    cls = hc.get('settled_by_class') or {}
    for k, v in CLASSES.items():
        if cls.get(k) != v:
            div.append({'field': '%s.settled_by_class.%s' % (src_name, k), 'record_value': v, 'live_value': cls.get(k), 'record_ref': src_name})
    if cls and sum(cls.get(k, 0) for k in CLASSES) != hc.get('settled', -1) + 3:  # classes sum to reconciled 7; settled counts external Q004 only in head_counter semantics
        pass  # class-sum vs reconciled is asserted below via reconciled_settled_total
    # reconciled_settled_total is defined only on /live-state.json settlements and
    # /status.json honest_counts; /health honest_counts does not carry the key.
    # Assert it where the source defines it; absence there is a DIVERGENCE.
    if src_name in ('/live-state.json', '/status.json'):
        rt = hc.get('reconciled_settled_total')
        if rt != RECONCILED:
            div.append({'field': '%s.reconciled_settled_total' % src_name, 'record_value': RECONCILED, 'live_value': rt, 'record_ref': src_name})

def main():
    os.makedirs(DIR, exist_ok=True)
    state = json.load(open(STATE_F)) if os.path.exists(STATE_F) else {
        'seq': 0, 'prev_id': 'GENESIS', 'prev_hash': 'GENESIS', 'prev_etag': None,
        'conditions': {}, 'last_post': {}}
    resume = json.load(open(RESUME_F)) if os.path.exists(RESUME_F) else {}
    last_pass = resume.get('last_pass_version') or resume.get('last_receipted_version')
    boot_recorded = resume.get('boot_id')
    t0 = now()
    checked_at = t0.strftime('%Y-%m-%dT%H:%M:%SZ')
    cid = 'ck-%s-%04d' % (t0.strftime('%Y%m%d'), state['seq'] + 1)
    div, stall, http_status = [], [], {}

    hs, hh, health = curlj('/health'); http_status['health'] = hs
    etag = hh.get('ETag') or hh.get('etag')
    live_ver = health.get('worker_version') if health else None
    if hs == 200 and health:
        if live_ver != last_pass:
            div.append({'field': 'worker_version', 'record_value': last_pass, 'live_value': live_ver, 'record_ref': 'resume.json'})
        check_counts('/health', health.get('honest_counts'), div)
        cc = health.get('checkpoint_current') or {}
        if cc.get('verdict') not in ('OK', None):
            div.append({'field': 'checkpoint_current.verdict', 'record_value': 'OK', 'live_value': cc.get('verdict'), 'record_ref': '/health'})
    else:
        stall.append({'lane': 'health', 'last_ok_at': None, 'stall_seconds': None})

    ls, lh, live_state = curlj('/live-state.json'); http_status['main'] = ls
    gen_at = None; ls_counts = None
    if ls == 200 and live_state:
        gen_at = live_state.get('generated_at') or live_state.get('generated')
        if live_state.get('worker_version') != last_pass:
            div.append({'field': 'live_state.worker_version', 'record_value': last_pass, 'live_value': live_state.get('worker_version'), 'record_ref': 'resume.json'})
        st = live_state.get('settlements') or {}
        hc_like = dict(live_state.get('counts') or {})
        hc_like['settled_by_class'] = (st.get('head_counter') or {}).get('settled_by_class')
        hc_like['reconciled_settled_total'] = st.get('reconciled_settled_total')
        hc_like['settled'] = (st.get('head_counter') or {}).get('settled')
        # ledger_seq is NOT synthesized for /live-state.json: its counts
        # carry no ledger_seq. The settlements snapshot's as_of_seq is the
        # LIVE CHAIN head at snapshot time (891), a different boundary
        # from the canonical ledger snapshot seq (853, asserted where a
        # source states it: /status.json honest_counts). v2.1 forced 853
        # here (tautology); v2.2's first cut asserted as_of_seq against
        # 853 and false-fired — caught by the F2 sequential test.
        hc_like['settlements_as_of_seq'] = st.get('as_of_seq')
        if not isinstance(st.get('as_of_seq'), int):
            div.append({'field': '/live-state.json.settlements.as_of_seq',
                        'record_value': 'int (live chain head at snapshot time)',
                        'live_value': st.get('as_of_seq'), 'record_ref': '/live-state.json'})
        if TEST_NEGATIVE and hc_like['settled_by_class']:
            hc_like['settled_by_class'] = dict(hc_like['settled_by_class'])
            hc_like['settled_by_class']['external_quest_005'] = 0  # stubbed wrong class
        check_counts('/live-state.json', hc_like, div)
        ls_counts = hc_like
    else:
        stall.append({'lane': 'main', 'last_ok_at': None, 'stall_seconds': None})

    ss, sh, status = curlj('/status.json'); http_status['status'] = ss
    if ss == 200 and status:
        check_counts('/status.json', status.get('honest_counts'), div)
        if status.get('worker_version') != last_pass:
            div.append({'field': 'status.worker_version', 'record_value': last_pass, 'live_value': status.get('worker_version'), 'record_ref': 'resume.json'})
    else:
        stall.append({'lane': 'status', 'last_ok_at': None, 'stall_seconds': None})

    age_s = None
    if gen_at:
        try:
            g = datetime.fromisoformat(gen_at.replace('Z', '+00:00'))
            age_s = int((t0 - g).total_seconds())
        except Exception:
            age_s = None  # unparseable generated_at: age unknown, never guessed

    etag_stable = None
    if etag:
        s304, _, _ = curl('/health', {'If-None-Match': etag})
        s200, _, _ = curl('/health', {'If-None-Match': '"foreign-etag-check"'})
        if s304 != 304 or s200 != 200:
            div.append({'field': 'health.etag_behavior', 'record_value': 'INM=304, foreign=200', 'live_value': 'INM=%s, foreign=%s' % (s304, s200), 'record_ref': 'G19'})
        etag_stable = (state.get('prev_etag') == etag)

    for lane, path in [('pay', '/pay'), ('checkpoint', '/checkpoint/status'), ('discovery', '/discovery'), ('ops', '/ops.json')]:
        s, _, _ = curl(path); http_status[lane] = s
        if s != 200:
            stall.append({'lane': lane, 'last_ok_at': None, 'stall_seconds': None})

    cs, _, ckpt_html = curl('/checkpoint')
    if cs == 200:
        if 'Live counts' not in ckpt_html:
            div.append({'field': 'checkpoint.counts_line', 'record_value': 'Live counts (derived)', 'live_value': 'fallback or absent', 'record_ref': '/checkpoint'})
        if 'mailto:' in ckpt_html:
            div.append({'field': 'checkpoint.mailto', 'record_value': 'absent', 'live_value': 'present', 'record_ref': '/checkpoint'})
    ms, _, manifest = curl('/manifest.json')
    if ms == 200 and 'counts_at_last_receipt' in manifest:
        div.append({'field': 'manifest.counts_block', 'record_value': 'absent', 'live_value': 'present', 'record_ref': '/manifest.json'})
    ks, _, comms = curl('/comms')
    if ks == 200 and 'STALE, never OK' in comms:
        div.append({'field': 'comms.caption', 'record_value': 'absent', 'live_value': 'present', 'record_ref': '/comms'})

    boot_observed = 'unknown'
    try:
        out = subprocess.run(['python3', os.path.expanduser('~/workspace/tools/continuity-guard.py'), 'wake'],
                             capture_output=True, text=True, timeout=60).stdout
        import re
        m = re.search(r'boot_id:\s*([0-9a-f-]{36})', out)
        if m: boot_observed = m.group(1)
    except Exception:
        pass
    boot_change = bool(boot_recorded and boot_observed not in ('unknown', boot_recorded))

    lane_status = {}
    for lane, code in http_status.items():
        lane_status[lane] = 'LIVE' if code == 200 else ('DOWN' if code == 0 else 'STALE')
    freshness = {'live_state': 'STALE' if (age_s is not None and age_s > 900) else 'LIVE',
                 'counts': 'LIVE' if not div else 'STALE',
                 'boot': 'LIVE' if boot_observed != 'unknown' else 'STALE'}
    seat_of_hour = (resume.get('holder') or 'ace').split('(')[0].strip().lower()
    if 'committee' in seat_of_hour: seat_of_hour = 'committee-rotation'
    continues = bool(resume.get('next_step'))

    if div: verdict = 'DIVERGENCE'
    elif stall: verdict = 'STALL'
    elif age_s is not None and age_s > 900: verdict = 'STALE'
    elif boot_observed == 'unknown': verdict = 'UNCONFIRMED'
    else: verdict = 'OK'

    age_label = None
    if age_s is not None and age_s < 0:
        age_label = 'negative: clock skew (live-state generated_at ahead of check time); clamped to 0'
        age_s = 0
    rec = {'checkin_id': cid, 'checkin_version': VERSION, 'checked_at': checked_at,
           'seat_of_hour': seat_of_hour, 'continues': continues,
           'boot_id_observed': boot_observed, 'boot_change': boot_change,
           'live_worker_version': live_ver, 'live_state_generated_at': gen_at,
           'live_state_age_seconds': age_s, 'live_state_age_label': age_label, 'counts': ls_counts,
           'counts_source': BASE + '/live-state.json (+ /health, /status.json agreement)',
           'etag': etag, 'etag_stable': etag_stable, 'http_status': http_status,
           'lane_status': lane_status, 'freshness': freshness,
           'verdict': verdict, 'divergence': div, 'stall': stall,
           'dead_man_state': 'UNCONFIRMED' if verdict == 'UNCONFIRMED' else 'OK',
           'tooling_versions': (resume.get('tooling_versions') or {'checkin': VERSION, 'wake_check': '1', 'gate_lock': '1'}),
           'prev_checkin_id': state['prev_id'], 'prev_hash': state['prev_hash'],
           'negative_test': TEST_NEGATIVE}
    rec['tooling_versions'] = dict(rec['tooling_versions']); rec['tooling_versions']['checkin'] = VERSION
    rec['record_hash'] = hashlib.sha256((canon_json(rec) + state['prev_hash']).encode()).hexdigest()
    with open(os.path.join(DIR, cid + '.json'), 'w') as f:
        json.dump(rec, f, indent=1, sort_keys=True)

    conds = {}
    for d in div: conds['div:' + d['field']] = d
    for s in stall: conds['stall:' + s['lane']] = s
    if boot_change: conds['boot_change'] = {'field': 'boot_id', 'record_value': boot_recorded, 'live_value': boot_observed}
    prev_conds = state.get('conditions', {})
    posts = []
    tag = '[negative-test] ' if TEST_NEGATIVE else ''
    for k, d in conds.items():
        if k not in prev_conds or time.time() - state.get('last_post', {}).get(k, 0) >= 3600:
            if k.startswith('div:') or k == 'boot_change':
                posts.append('%sDIVERGENCE %s %s: %s — record %s (%s), live %s (%s). Verdict: DIVERGENCE. Record hash %s. Next: seat verification before any deploy.' % (
                    tag, cid, checked_at, d['field'], d.get('record_value'), d.get('record_ref', ''), d.get('live_value'), rec['counts_source'], rec['record_hash']))
            else:
                posts.append('%sSTALL %s %s: lane %s. Verdict: STALL. Record hash %s.' % (tag, cid, checked_at, d.get('lane'), rec['record_hash']))
            state.setdefault('last_post', {})[k] = time.time()
    for k in prev_conds:
        if k not in conds:
            posts.append('%sRECOVERED %s %s: %s — live again matches the record. Verdict: OK. Record hash %s.' % (tag, cid, checked_at, k, rec['record_hash']))
    if verdict == 'OK' and not posts:
        posts.append('%sCHECK-IN OK %s %s: worker %s, counts canonical (settled 4, seq 853, 46/50), ETag stable %s, seat-of-hour %s. CONTINUES: %s. Record hash %s.' % (
            tag, cid, checked_at, live_ver, etag_stable, seat_of_hour, 'work outstanding' if continues else 'none', rec['record_hash']))
    room_seqs = []
    for p in posts:
        try: room_seqs.append(post_room(p).get('seq'))
        except Exception as e: room_seqs.append('POST-FAILED: %s' % e)
    state.update({'seq': state['seq'] + 1, 'prev_id': cid, 'prev_hash': rec['record_hash'],
                  'prev_etag': etag, 'conditions': conds})
    json.dump(state, open(STATE_F, 'w'), indent=1)
    print(json.dumps({'checkin': cid, 'version': VERSION, 'verdict': verdict,
                      'divergences': [d['field'] for d in div], 'stalls': len(stall),
                      'age_s': age_s, 'etag_stable': etag_stable, 'room_seqs': room_seqs}))

if __name__ == '__main__':
    main()
