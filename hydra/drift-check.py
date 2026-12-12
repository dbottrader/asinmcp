#!/usr/bin/env python3
"""Hydra drift check: probe every head, compare live vs hydra.json pins.
Exit 0 = zero drift. Exit 1 = drift or unreachable head. Stdlib only."""
import json, sys, time, urllib.request

MANIFEST = json.load(open(__file__.rsplit("/", 1)[0] + "/hydra.json"))
fails = []

def fetch(url, data=None):
    last = None
    for attempt in range(3):  # egress flakes are not drift; retry before failing
        try:
            req = urllib.request.Request(url, data=data, headers={"user-agent": "asin-hydra-drift/0.1", "content-type": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except Exception as e:
            last = e; time.sleep(2 * (attempt + 1))
    raise last

def check(name, url, expect_status=200, expect_json=None):
    try:
        status, body = fetch(url)
    except Exception as e:
        fails.append(f"{name} {url} UNREACHABLE {e}"); print(f"FAIL {name} {url} {e}"); return
    if status != expect_status:
        fails.append(f"{name} status {status} != {expect_status}"); print(f"FAIL {name} {url} status={status}"); return
    if expect_json:
        try: got = json.loads(body)
        except Exception: fails.append(f"{name} non-JSON"); print(f"FAIL {name} non-JSON"); return
        for k, v in expect_json.items():
            if got.get(k) != v:
                fails.append(f"{name} {k}={got.get(k)!r} != pinned {v!r}")
                print(f"DRIFT {name} {k}: live={got.get(k)!r} pinned={v!r}"); return
    print(f"OK   {name} {url}")

for head, cfg in MANIFEST["heads"].items():
    if "probe" in cfg: check(head, cfg["probe"], cfg.get("expect_status", 200))
    for p in cfg.get("probes", []):
        check(head, p["url"], p.get("expect_status", 200), p.get("json"))

# MCP tool count pin
try:
    _, body = fetch("https://asin-hhc.org/mcp", json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).encode())
    n = len(json.loads(body)["result"]["tools"])
    print(f"{'OK  ' if n == 10 else 'DRIFT'} mcp tools/list count={n} pinned=10")
    if n != 10: fails.append(f"mcp tools {n} != 10")
except Exception as e:
    fails.append(f"mcp tools/list {e}"); print(f"FAIL mcp tools/list {e}")

print("ZERO DRIFT" if not fails else f"DRIFT: {len(fails)} failure(s)")
sys.exit(1 if fails else 0)
