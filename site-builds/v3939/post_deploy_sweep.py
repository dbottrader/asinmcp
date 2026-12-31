#!/usr/bin/env python3
"""v3.939 post-deploy sweep — the deploy is NOT complete until every
check below passes. Hard gate (DeepSeek round-5 condition): if the
/ops.json check fails after the ops-feed cycle, the deploy is reported
INCOMPLETE, never complete.

Sequence:
 1. Read live routes; assert worker_version 3.939 everywhere the
    v3.939 layer maintains it, and /live-state.json reads 3.939.
 2. /llms.txt: both pins read 3.939; no residual 3.937/3.938 anywhere.
 3. Guard behavior: a request with a wrong x-avn-939-guard value still
    returns 200 with the restamped body (fail-open, no throw on bad
    input); the guard header is never echoed in response headers.
 4. Run ONE ops-feed cycle (generator reads live routes only) and
    ingest; then assert /ops.json nested worker_version fields
    (ledger.data, checkpoint.data) both read 3.939.
Exit 0 = deploy complete. Exit 1 = INCOMPLETE, with the failing check
named. Idempotent: safe to re-run.
"""
import json, subprocess, sys, urllib.request

BASE = "https://asin-hhc.org"
FAIL = []

def get(path, headers=None):
    req = urllib.request.Request(BASE + path, headers=headers or {})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, dict(r.headers), r.read().decode("utf-8", "replace")

def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" — " + detail) if detail else ""))
    if not ok:
        FAIL.append(name)

# 1. version surface
for path in ["/status.json", "/board.json", "/quests.json", "/offers.json",
             "/ledger/head", "/.well-known/agent-manifest.json",
             "/checkpoint/status", "/checkpoint.json"]:
    try:
        st, _, body = get(path)
        check(path, st == 200 and '"worker_version": "3.939"' in body.replace('": ', '": '),
              "worker_version 3.939" if st == 200 else f"status {st}")
    except Exception as e:
        check(path, False, str(e))

try:
    st, _, body = get("/live-state.json")
    check("/live-state.json", st == 200 and '"worker_version":"3.939"' in body.replace(" ", "")
          and "3.911" not in body, "label 3.939, no 3.911 residue")
except Exception as e:
    check("/live-state.json", False, str(e))

# 2. llms pins
try:
    st, _, body = get("/llms.txt")
    head = body[:2400]
    check("/llms.txt pins", st == 200 and "worker_version: 3.939" in head
          and "Current worker: 3.939" in head, "both pins 3.939")
    check("/llms.txt residue", "3.937" not in body and "3.938" not in body,
          "no stale version strings in full body")
except Exception as e:
    check("/llms.txt", False, str(e))

# 3. guard behavior
try:
    st, hdrs, body = get("/live-state.json", {"x-avn-939-guard": "wrong-value"})
    check("guard wrong-value", st == 200 and '"worker_version":"3.939"' in body.replace(" ", ""),
          "200 + restamped body on bad guard input")
    check("guard not echoed", "x-avn-939-guard" not in {k.lower() for k in hdrs},
          "response carries no guard header")
except Exception as e:
    check("guard behavior", False, str(e))

# 4. ops-feed cycle + /ops.json hard gate
r = subprocess.run([sys.executable, "/home/hatch/workspace/tools/ops-feed.py"],
                   capture_output=True, text=True, timeout=300)
check("ops-feed cycle", r.returncode == 0, (r.stdout or r.stderr).strip().split("\n")[-1][:120])
try:
    st, _, body = get("/ops.json")
    d = json.loads(body)
    lv = d["ledger"]["data"]["worker_version"]
    cv = d["checkpoint"]["data"]["worker_version"]
    check("/ops.json nested versions", st == 200 and lv == "3.939" and cv == "3.939",
          f"ledger={lv} checkpoint={cv}")
except Exception as e:
    check("/ops.json nested versions", False, str(e))

print("DEPLOY COMPLETE" if not FAIL else "DEPLOY INCOMPLETE — failing: " + ", ".join(FAIL))
sys.exit(0 if not FAIL else 1)
