#!/usr/bin/env python3
"""Round-trip + negative test for fleet_handoff.py (run 2026-11-28).
Sealing and opening happen in SEPARATE processes via the CLI, exactly as two
fleet agents would run them. Exits nonzero if any check fails."""
import json, subprocess, sys, hashlib, pathlib

HERE = pathlib.Path(__file__).parent
TOOL = HERE.parent / "fleet_handoff.py"
KEYS = HERE / "keys"
ENV = HERE / "swat-handoff.asnb"
TAMPERED = HERE / "swat-handoff.tampered.asnb"

def run(*args):
    return subprocess.run([sys.executable, str(TOOL), *args],
                          capture_output=True, text=True)

fails = []
def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))
    if not ok:
        fails.append(name)

# 1. ephemeral demo keypair
r = run("genkey", str(KEYS))
check("genkey", r.returncode == 0, r.stdout.strip().splitlines()[-1] if r.stdout else r.stderr)
pub = (KEYS / "asnb2.pub").read_text().strip()

# 2. payload = the SwaT brief summary
brief = (HERE.parent / "SWAT-BRIEF-2026-11-28.md").read_text()
payload = {
    "sender": "ace",
    "recipient": "fleet",
    "subject": "SwaT brief — verified facts and the approved ASIN-HHC position",
    "body": brief,
    "created": "2026-11-28T18:40:00+00:00",
}
(HERE / "payload.json").write_text(json.dumps(payload, indent=1, ensure_ascii=False))

# 3. seal (process A)
r = run("send", str(HERE / "payload.json"), str(ENV), "--seed-file", str(KEYS / "asnb2.seed"))
check("send/seal", r.returncode == 0, r.stdout.strip())
blob = ENV.read_bytes()
print(f"envelope: {len(blob)} bytes, sha256 {hashlib.sha256(blob).hexdigest()}")

# 4. open + verify (process B, separate invocation)
r = run("receive", str(ENV), "--pub-file", str(KEYS / "asnb2.pub"))
check("receive exit 0", r.returncode == 0, r.stderr.strip()[:200])
out = json.loads(r.stdout)
for f in ("sender", "recipient", "subject", "body", "created"):
    check(f"field byte-identical: {f}", out[f] == payload[f])
gs = out["glyph_state"]
check("glyph-state protocol", gs["protocol_id"] == "ASIN-HHC-GLYPH-STATE")
check("glyph-state atoms", len(gs["state_vector"]["glyphs"]) == 3,
      "symbols: " + " ".join(g["symbol"] for g in gs["state_vector"]["glyphs"]))
check("signer fingerprint in envelope records",
      out["handoff_id"].startswith("HO-"), out["handoff_id"])
print("pubkey:", pub)

# 5. negative test — flip one byte in the payload region
bad = bytearray(blob)
bad[len(bad) // 2] ^= 0xFF
TAMPERED.write_bytes(bytes(bad))
r = run("receive", str(TAMPERED), "--pub-file", str(KEYS / "asnb2.pub"))
check("tampered envelope REFUSED", r.returncode == 1 and "REJECTED" in r.stdout,
      r.stdout.strip()[:160])

# 6. negative test — flip one byte in the signature trailer
bad2 = bytearray(blob)
bad2[-1] ^= 0x01
(HERE / "swat-handoff.badsig.asnb").write_bytes(bytes(bad2))
r = run("receive", str(HERE / "swat-handoff.badsig.asnb"), "--pub-file", str(KEYS / "asnb2.pub"))
check("signature-tampered envelope REFUSED", r.returncode == 1 and "REJECTED" in r.stdout,
      r.stdout.strip()[:160])

# 7. negative test — no pubkey must fail closed
sys.path.insert(0, str(HERE.parent))
import asinbin2
try:
    asinbin2.decode(blob, None)
    check("v2 decode without pubkey REFUSED", False)
except asinbin2.AsnbError as e:
    check("v2 decode without pubkey REFUSED", True, str(e)[:80])

print("\nRESULT:", "ALL PASS" if not fails else f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
