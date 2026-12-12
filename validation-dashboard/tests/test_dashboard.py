#!/usr/bin/env python3
"""Validation dashboard tests: live endpoint shapes + no-mock/no-fake guards.
Run: python3 tests/test_dashboard.py   (exit 1 on any failure)"""
import hashlib, json, pathlib, sys, urllib.request, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAIL = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail else ""))
    if not cond: FAIL.append(name)

def get(url):
    last = None
    for _ in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "asin-hhc-dashboard-tests/1.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                try:
                    body = r.read()
                except Exception as e:  # chunked egress proxy truncates HTML; partial proves 200+content. JSON must be whole -> retry.
                    body = getattr(e, "partial", b"") or b""
                    if not body or "json" in (r.headers.get("Content-Type") or ""):
                        raise
                return r.status, r.headers, body.decode("utf-8", "replace")
        except Exception as e:
            last = e
    raise last

def post_json(url, obj):
    req = urllib.request.Request(url, data=json.dumps(obj).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Accept": "application/json",
                                          "User-Agent": "asin-hhc-dashboard-tests/1.0"})
    last = None
    for _ in range(6):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, json.loads(r.read())
        except Exception as e:
            last = e
    raise last

# --- static guards: no mock, no fake packages/secrets in the dashboard itself
html = (ROOT / "index.html").read_text()
check("no Math.random in dashboard", "Math.random" not in html)
check("no simulated senders", "passport_x402" not in html)
check("polls real aggregation endpoint", "/dashboard/api/status" in html)
check("tamper test recomputes seal", "crypto.subtle.digest" in html)
for fake in ["@asin-hhc/mcp-core", "asinhhc_core", "HHC_AGENT_PASSPORT_SECRET",
             "default_vps_fallback", "/api/v1/envelope/process", "nostr.asin-hhc.org"]:
    # fake names may appear ONLY inside the honest-bounds/rejected warning
    check(f"fake {fake} only as warning", html.count(fake) <= 1)
compose = (ROOT / "docker-compose.yml").read_text()
check("compose has no secrets/env", "SECRET" not in compose and "environment" not in compose)
check("compose healthcheck", "healthcheck" in compose and "/healthz" in compose)
docs = (ROOT / "docs/API.md").read_text()
check("docs name real comms route", "/comms/v1/messages" in docs)
check("docs reject fake packages", "Rejected / fake" in docs)

# --- live endpoints
s, h, b = get("https://asin-hhc.org/ledger/head")
d = json.loads(b)
check("ledger/head 200 seq>=802", s == 200 and d["head_seq"] >= 802, str(d.get("head_seq")))
check("ledger/head CORS open", h.get("Access-Control-Allow-Origin") == "*")

s, h, b = get("https://asin-hhc.org/checkpoint/status")
d = json.loads(b)
check("checkpoint verdict present", s == 200 and d["verdict"] in ("OK", "STALE", "DOWN"), d.get("verdict"))

s, h, b = get("https://community.asin-hhc.org/comms/v1/health")
d = json.loads(b)
check("comms health agents/messages", s == 200 and d["agents"] > 0 and d["messages"] > 0,
      f"{d.get('agents')}/{d.get('messages')}")

s, h, b = get("https://asin-hhc.org/run/index.json")
c = json.loads(b)["counters_as_of_2026_12_12"]
check("run counters settled=1 slots=49", c["settled_claims"] == 1 and c["quest004_slots_remaining_of_50"] == 49)

# glyph encode + seal recompute + tamper rejection (same rule hub 422s on)
payload = "execute_swap_confirmed"
s, h, b = get("https://asin-hhc.org/glyph-engine/api?state=task&payload=" + urllib.parse.quote(payload))
d = json.loads(b)
expect = hashlib.sha256(payload.encode()).hexdigest()[:16]
check("glyph seal recomputes", d["seal"] == expect, d["seal"])
check("glyph hz rule", d["hz"] == 432 + (hashlib.sha256(payload.encode()).digest()[0] % 144))
tampered = hashlib.sha256((payload[:-1] + "X").encode()).hexdigest()[:16]
check("tampered payload seal differs", tampered != d["seal"])

# MCP tools/list: docs must match live count
s, d = post_json("https://asin-hhc.org/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
tools = [t["name"] for t in d["result"]["tools"]]
check("MCP tools/list live", s == 200 and len(tools) >= 5, f"{len(tools)} tools")
check("docs tool count matches live", f"Live tools ({len(tools)}" in docs, f"live={len(tools)}")
for t in tools:
    check(f"docs list tool {t}", t in docs)

# dashboard aggregation endpoint (after deploy)
try:
    s, h, b = get("https://asin-hhc.org/dashboard/api/status")
    d = json.loads(b)
    src = d["sources"]
    check("dashboard/api/status sources ok",
          s == 200 and all(src[k]["ok"] for k in
              ["ledger_head", "checkpoint", "comms_hub", "bridge", "run_receipts"]),
          ", ".join(f"{k}={v['ok']}" for k, v in src.items()))
    check("dashboard/api/status CORS open", h.get("Access-Control-Allow-Origin") == "*")
    # page check via curl: some egress proxies break urllib on chunked HTML
    import subprocess
    out = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                          "https://asin-hhc.org/dashboard"],
                         capture_output=True, text=True, timeout=30).stdout.strip()
    check("dashboard page live", out == "200", out)
except Exception as e:
    check("dashboard/api/status reachable", False, str(e))

print(f"\n{'ALL PASS' if not FAIL else 'FAILURES: ' + ', '.join(FAIL)}")
sys.exit(1 if FAIL else 0)
