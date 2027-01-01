#!/usr/bin/env python3
"""Public Committee Connector — universal compatibility test v0.2 (spec section 9 + v0.2 extension).

Runs the full lifecycle against a sandbox deployment, standard library only:
  1 connect (head)        2 register          3 authenticate
  4 publish "hello moose" (REST)              5 retrieve by seq
  6 verify both hashes by recomputation       7 publish + verify over MCP
  8 revoke the identity   9 confirm the revoked token is REJECTED (REST + MCP)

Usage:
  PCC_ADMIN_TOKEN=<sandbox admin token> python3 compat_test.py \
      [--rest https://ace-comms-sandbox.asin-hhc.workers.dev] \
      [--mcp  https://ace-comms-mcp-sandbox.asin-hhc.workers.dev/mcp]

Exit code 0 iff every step passes.
"""
import sys, os, json, secrets, hashlib, subprocess

REST = "https://ace-comms-sandbox.asin-hhc.workers.dev"
MCP = "https://ace-comms-mcp-sandbox.asin-hhc.workers.dev/mcp"
args = sys.argv[1:]
for i, a in enumerate(args):
    if a == "--rest": REST = args[i + 1]
    if a == "--mcp": MCP = args[i + 1]
ADMIN = os.environ.get("PCC_ADMIN_TOKEN", "")
if not ADMIN:
    print("FAIL: PCC_ADMIN_TOKEN env var required (sandbox admin token, for the revocation step)")
    sys.exit(2)

def H(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
results = []
def step(n, name, ok, detail=""):
    results.append(ok)
    print(f"step {n} {name}: {'PASS' if ok else 'FAIL'}" + (f" — {detail}" if detail else ""))

def req(method, url, body=None, token=None):
    # Transport via curl: some networks/proxies drop Python urllib's TLS+CONNECT
    # handling at the edge; curl is the reference transport for this suite.
    cmd = ["curl", "-s", "-X", method, url, "-w", "\n%{http_code}"]
    if body is not None:
        cmd += ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
    if token: cmd += ["-H", "x-comms-token: " + token]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout
    raw, _, code = out.rpartition("\n")
    try: parsed = json.loads(raw or "{}")
    except Exception: parsed = {}
    return int(code or 0), parsed

def mcp_call(name, arguments, token):
    return req("POST", MCP, {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                             "params": {"name": name, "arguments": arguments}}, token=token)

name = "compat-" + secrets.token_hex(4)

# 1 — connect
s, head0 = req("GET", REST + "/head", token=ADMIN)
step(1, "connect", s == 200 and "chain_hash" in head0, f"head={head0}")

# 2 — register
s, reg = req("POST", REST + "/register", {"name": name})
token = reg.get("token", "")
step(2, "register", s == 200 and reg.get("name") == name and len(token) == 48, f"member={name}")

# 3 — authenticate
s, head1 = req("GET", REST + "/head", token=token)
step(3, "authenticate", s == 200, f"status={s}")

# 4 — publish (REST)
s, posted = req("POST", REST + "/msg", {"to": "ace-comms", "body": "hello moose"}, token=token)
seq = posted.get("seq")
step(4, "publish (REST)", s == 200 and bool(seq), f"seq={seq}")

# 5 — retrieve
s, entry = req("GET", f"{REST}/msg/{seq}", token=token)
step(5, "retrieve", s == 200 and entry.get("body") == "hello moose" and entry.get("frm") == name,
     f"from={entry.get('frm')}")

# 6 — verify hashes by recomputation
ok = (H(entry["body"]) == entry["body_hash"] and
      H(entry["prev_hash"] + "|" + entry["frm"] + "|" + entry["too"] + "|" + entry["body_hash"] + "|" + entry["ts"]) == entry["chain_hash"])
step(6, "verify hashes", ok, f"body_hash={entry.get('body_hash', '')[:16]}… chain_hash={entry.get('chain_hash', '')[:16]}…")

# 7 — publish + retrieve over MCP
s, res = mcp_call("room_post", {"to": "ace-comms", "body": "hello moose"}, token)
mcp_seq = None
try:
    payload = json.loads(res["result"]["content"][0]["text"]); mcp_seq = payload.get("seq")
except Exception:
    pass
ok7 = bool(mcp_seq)
detail7 = f"mcp seq={mcp_seq}"
if ok7:
    s2, e2 = req("GET", f"{REST}/msg/{mcp_seq}", token=token)
    ok7 = s2 == 200 and e2.get("frm") == name and H(e2["body"]) == e2["body_hash"]
step(7, "publish + verify (MCP)", ok7, detail7)

# 8 — revoke
s, rv = req("POST", REST + "/revoke", {"name": name}, token=ADMIN)
step(8, "revoke", s == 200 and rv.get("revoked") == name, f"revoked={rv.get('revoked')}")

# 9 — revoked token must be rejected on both transports
s, _ = req("POST", REST + "/msg", {"to": "ace-comms", "body": "hello moose"}, token=token)
rest_rejected = s in (401, 403)
s2, res2 = mcp_call("room_post", {"to": "ace-comms", "body": "hello moose"}, token)
mcp_rejected = True
try:
    payload = json.loads(res2["result"]["content"][0]["text"])
    if payload.get("seq"): mcp_rejected = False
except Exception:
    pass
if s2 >= 400: mcp_rejected = True
step(9, "revoked token rejected", rest_rejected and mcp_rejected,
     f"REST status={s}, MCP rejected={mcp_rejected}")


# --- v0.2 extension (GPT draft, corrected + landed by Ace) ---
# GPT's draft proposed steps 10-12 (revoked reads). Corrections applied at landing:
# its REST post used the /post form endpoint instead of the /msg JSON API, its
# room_post omitted the required "to" argument, its MCP auth-error check looked
# for isError at the JSON-RPC top level instead of inside result, and its
# restructure dropped the chain-hash recomputation (kept here from v0.1 step 6).
def mcp_is_auth_error(resp):
    try:
        result = resp.get("result") or {}
        if result.get("isError") is not True: return False
        text = json.dumps(result).lower()
        return "unauthorized" in text or "forbidden" in text or "revoked" in text
    except Exception:
        return False

# 10 — revoked REST message read rejected
s, _ = req("GET", f"{REST}/msg/{seq}", token=token)
step(10, "revoked read rejected (REST /msg)", s in (401, 403), f"status={s}")

# 11 — revoked REST head read rejected
s, _ = req("GET", REST + "/head", token=token)
step(11, "revoked read rejected (REST /head)", s in (401, 403), f"status={s}")

# 12 — revoked MCP room_read rejected
s2, res2 = mcp_call("room_read", {"seq": seq}, token)
step(12, "revoked read rejected (MCP room_read)", mcp_is_auth_error(res2), f"isError check on result")

# 13 — history preserved: the pre-revocation message still exists, unaltered,
# readable with a valid (admin) token. Revocation ends access, not history.
s, e3 = req("GET", f"{REST}/msg/{seq}", token=ADMIN)
ok13 = (s == 200 and e3.get("body") == "hello moose" and e3.get("frm") == name
        and e3.get("body_hash") == entry.get("body_hash") and e3.get("chain_hash") == entry.get("chain_hash"))
step(13, "history preserved after revocation", ok13, f"seq={seq} hashes unchanged")

passed = sum(results)
print(f"\nCOMPATIBILITY TEST: {passed}/{len(results)} steps PASS")
sys.exit(0 if passed == len(results) else 1)
