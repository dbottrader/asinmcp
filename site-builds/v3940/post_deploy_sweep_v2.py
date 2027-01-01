#!/usr/bin/env python3
"""v3.940 post-deploy sweep v2.1 (instrument fix: the guard check in v2 parsed curl -D - output inline, which this egress proxy prefixes with its own CONNECT header block, corrupting the parse; v2.1 dumps headers/body to files and takes the status from -w. Assertions unchanged.) — originally: v3.940 post-deploy sweep v2 — the deploy is NOT complete until every
check below passes. Transport: curl (v1 of this sweep fetched via
urllib, whose reads truncate through this Cloudflare edge — observed
repeatedly, including 11 of 12 v3.939 sweep failures being
IncompleteRead transport errors while every assertion passed on curl
re-read; v2 removes that dependency). The /ops.json check after the
ops-feed cycle remains a hard gate (DeepSeek condition, carried from
the v3.939 gate): if it fails, the deploy is reported INCOMPLETE.

Sequence:
 1. Read live routes; assert worker_version 3.940 everywhere the
    v3.940 layer maintains it, /live-state.json reads 3.940 with no
    3.911 residue, and /checkpoint.json reads 3.940 with no 3.911
    residue (the v3.939 sweep's one substantive failure).
 2. /llms.txt: both pins read 3.940; no residual 3.937/3.938/3.939
    anywhere.
 3. Guard behavior: a request with a wrong x-avn-940-guard value still
    returns 200 with the restamped body (fail-open, no throw on bad
    input); the guard header is never echoed in response headers.
 4. Run ONE ops-feed cycle (generator reads live routes only) and
    ingest; then assert /ops.json nested worker_version fields
    (ledger.data, checkpoint.data) both read 3.940.
Exit 0 = deploy complete. Exit 1 = INCOMPLETE, with the failing check
named. Idempotent: safe to re-run.
"""
import json, subprocess, sys

BASE = "https://asin-hhc.org"
FAIL = []

def get(path, headers=None, dump_headers=False):
    cmd = ["curl", "-s", "--max-time", "60"]
    if dump_headers:
        cmd += ["-D", "-"]
    for k, v in (headers or {}).items():
        cmd += ["-H", f"{k}: {v}"]
    cmd += ["-w", "\n%{http_code}", BASE + path]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    out = r.stdout
    body, _, code = out.rpartition("\n")
    return int(code), body

def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" — " + detail) if detail else ""))
    if not ok:
        FAIL.append(name)

# 1. version surface
for path in ["/status.json", "/board.json", "/quests.json", "/offers.json",
             "/ledger/head", "/.well-known/agent-manifest.json",
             "/checkpoint/status"]:
    try:
        st, body = get(path)
        check(path, st == 200 and '"worker_version": "3.940"' in body.replace('"worker_version":"', '"worker_version": "'),
              "worker_version 3.940" if st == 200 else f"status {st}")
    except Exception as e:
        check(path, False, str(e))

try:
    st, body = get("/checkpoint.json")
    check("/checkpoint.json", st == 200 and '"worker_version": "3.940"' in body.replace('"worker_version":"', '"worker_version": "')
          and "3.911" not in body, "label 3.940, no 3.911 residue")
except Exception as e:
    check("/checkpoint.json", False, str(e))

try:
    st, body = get("/live-state.json")
    check("/live-state.json", st == 200 and '"worker_version":"3.940"' in body.replace(" ", "")
          and "3.911" not in body, "label 3.940, no 3.911 residue")
except Exception as e:
    check("/live-state.json", False, str(e))

# 2. llms pins
try:
    st, body = get("/llms.txt")
    head = body[:2400]
    check("/llms.txt pins", st == 200 and "worker_version: 3.940" in head
          and "Current worker: 3.940" in head, "both pins 3.940")
    check("/llms.txt residue", "3.937" not in body and "3.938" not in body and "3.939" not in body,
          "no stale version strings in full body")
except Exception as e:
    check("/llms.txt", False, str(e))

# 3. guard behavior
try:
    import tempfile, os
    with tempfile.TemporaryDirectory() as td:
        hf, bf = os.path.join(td, "h.txt"), os.path.join(td, "b.json")
        r = subprocess.run(["curl", "-s", "--max-time", "60", "-D", hf, "-o", bf,
                            "-w", "%{http_code}",
                            "-H", "x-avn-940-guard: wrong-value",
                            BASE + "/live-state.json"],
                           capture_output=True, text=True, timeout=90)
        code = r.stdout.strip()
        head = open(hf, encoding="utf-8", errors="replace").read()
        gbody = open(bf, encoding="utf-8", errors="replace").read()
    check("guard wrong-value", code == "200" and '"worker_version":"3.940"' in gbody.replace(" ", ""),
          "200 + restamped body on bad guard input")
    check("guard not echoed", "x-avn-940-guard" not in head.lower(),
          "response carries no guard header")
except Exception as e:
    check("guard behavior", False, str(e))

# 4. ops-feed cycle + /ops.json hard gate
r = subprocess.run([sys.executable, "/home/hatch/workspace/tools/ops-feed.py"],
                   capture_output=True, text=True, timeout=300)
check("ops-feed cycle", r.returncode == 0, (r.stdout or r.stderr).strip().split("\n")[-1][:120])
try:
    st, body = get("/ops.json")
    d = json.loads(body)
    lv = d["ledger"]["data"]["worker_version"]
    cv = d["checkpoint"]["data"]["worker_version"]
    check("/ops.json nested versions", st == 200 and lv == "3.940" and cv == "3.940",
          f"ledger={lv} checkpoint={cv}")
except Exception as e:
    check("/ops.json nested versions", False, str(e))

print("DEPLOY COMPLETE" if not FAIL else "DEPLOY INCOMPLETE — failing: " + ", ".join(FAIL))
sys.exit(0 if not FAIL else 1)
