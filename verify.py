#!/usr/bin/env python3
"""
ASIN-HHC zero-wallet verification demo — one command:  python3 verify.py

Fetches ONLY public data from https://asin-hhc.org (no wallet, no signup,
no keys, no API tokens) and recomputes the proofs locally:

  1. Ledger hash chain (https://asin-hhc.org/ledger/head + /ledger?since=N)
     Pinned canon published by the site (ledger/head "canon" field):
       v1 hash = sha256(json.dumps({ts, actor, kind, payload, prev_hash},
                    sort_keys=True, separators=(',', ':'),
                    ensure_ascii=True).encode()).hexdigest()
     Entries seq 1-15 are a disclosed "v0-compat" legacy segment: their
     hashes predate the pinned canon, so for those entries this script
     verifies prev_hash LINKAGE ONLY (exactly what the site discloses is
     verifiable) and does not claim a hash recompute for them.
  2. ASNB/3 test vectors (https://asin-hhc.org/anu28/api/vector.json and
     https://asin-hhc.org/challenge/test-vectors.json)
     Pinned formulas published by the site:
       hz   = 432 + (sha256(payload_utf8)[0] % 144)   # NO trailing newline
       seal = sha256(f"{glyph}{hz}{seq}{prev}{payload}"
                     .encode("utf-8")).hexdigest()[:16]  # no separators
     Bounds: ASNB/3 is UNKEYED tamper-evidence only. hz is a
     checksum/addressing value, not semantic meaning. The seal
     authenticates nobody; identity, payload truth, delivery and chain
     continuity beyond the supplied prev are NOT checked (site's own
     "not_checked" list).
  3. Cross-check: status.json honest_counts vs ledger head counts.

Transport: Python stdlib urllib first; if the local network mangles the
response (some proxies truncate urllib transfers), it falls back to the
system `curl` or `wget` binary if present. No third-party Python packages.

Options:
  --selftest   Negative control: after fetching, flip one byte of one
               fetched v1 ledger entry's payload IN MEMORY and re-run
               the checks. A correct verifier MUST print FAIL.
Exit code: 0 = PASS, 1 = FAIL.
"""

import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request

BASE = "https://asin-hhc.org"
GENESIS_PREV_LEDGER = "0" * 64
GENESIS_PREV_ASNB = "0" * 16


# ---------------------------------------------------------------- fetch ----
def fetch_bytes(url):
    """Fetch a URL. urllib first (stdlib), curl/wget as transport fallback."""
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "asin-hhc-verify-demo/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read()
    except Exception:
        pass  # fall through to system tools (some proxies truncate urllib)
    curl = shutil.which("curl")
    if curl:
        out = subprocess.run([curl, "-fsS", "-m", "60", url],
                             capture_output=True, timeout=90)
        if out.returncode == 0 and out.stdout:
            return out.stdout
    wget = shutil.which("wget")
    if wget:
        out = subprocess.run([wget, "-qO-", "-T", "60", url],
                             capture_output=True, timeout=90)
        if out.returncode == 0 and out.stdout:
            return out.stdout
    raise RuntimeError(f"could not fetch {url}")


def fetch_json(url):
    return json.loads(fetch_bytes(url).decode("utf-8"))


# ------------------------------------------------------------- ASNB /3 -----
def asnb_hz(payload):
    return 432 + (hashlib.sha256(payload.encode("utf-8")).digest()[0] % 144)


def asnb_seal(glyph, hz, seq, prev, payload):
    s = f"{glyph}{hz}{seq}{prev}{payload}"
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def check_asnb_vector(v):
    """Return list of problems for one vector dict (empty = valid)."""
    problems = []
    hz = asnb_hz(v["payload"])
    if hz != v["hz"]:
        problems.append(f"hz mismatch: computed {hz}, published {v['hz']}")
    seal = asnb_seal(v["glyph"], v["hz"], v["seq"], v["prev"], v["payload"])
    if seal != v["seal"]:
        problems.append(
            f"seal mismatch: computed {seal}, published {v['seal']}")
    return problems


# --------------------------------------------------------------- ledger ----
def ledger_v1_hash(entry):
    core = {"ts": entry["ts"], "actor": entry["actor"],
            "kind": entry["kind"], "payload": entry["payload"],
            "prev_hash": entry["prev_hash"]}
    blob = json.dumps(core, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def fetch_all_entries(head_seq):
    entries = []
    since = 0
    while len(entries) < head_seq:
        page = fetch_json(f"{BASE}/ledger?since={since}")
        batch = page["entries"]
        if not batch:
            break
        entries.extend(batch)
        since = batch[-1]["seq"]
    return entries


# ----------------------------------------------------------------- main ----
def main():
    selftest = "--selftest" in sys.argv[1:]
    failures = []
    lines = []

    head = fetch_json(f"{BASE}/ledger/head")
    head_seq, head_hash = head["head_seq"], head["head_hash"]
    status = fetch_json(f"{BASE}/status.json")

    entries = fetch_all_entries(head_seq)

    mutated_seq = None
    if selftest:
        # Negative control: flip one byte of one fetched v1 entry's payload
        # in memory only. Its stored hash is left untouched, so a correct
        # verifier must catch the recompute mismatch and FAIL.
        for e in entries:
            if e.get("canon") == "v1" and e["payload"]:
                first = e["payload"][0]
                e["payload"] = ("X" if first != "X" else "Y") + e["payload"][1:]
                mutated_seq = e["seq"]
                break

    # --- ledger checks -----------------------------------------------------
    if len(entries) != head["entry_count"]:
        failures.append(
            f"entry count: fetched {len(entries)}, head says "
            f"{head['entry_count']}")
    seqs = [e["seq"] for e in entries]
    if seqs != list(range(1, len(entries) + 1)):
        failures.append("seq numbers are not contiguous from 1")
    if entries and entries[0]["prev_hash"] != GENESIS_PREV_LEDGER:
        failures.append("genesis entry prev_hash is not 64 zero hex chars")

    linkage_breaks = []
    for prev_e, e in zip(entries, entries[1:]):
        if e["prev_hash"] != prev_e["hash"]:
            linkage_breaks.append(e["seq"])
    if linkage_breaks:
        failures.append(f"prev_hash linkage breaks at seq {linkage_breaks}")

    v1_checked = v0_checked = 0
    hash_mismatches = []
    for e in entries:
        if e.get("canon") == "v1":
            v1_checked += 1
            if ledger_v1_hash(e) != e["hash"]:
                hash_mismatches.append(e["seq"])
        else:  # v0-compat: disclosed legacy segment, linkage only
            v0_checked += 1
    if hash_mismatches:
        failures.append(f"v1 hash recompute mismatches at seq "
                        f"{hash_mismatches}")
    if entries and entries[-1]["hash"] != head_hash:
        failures.append("last entry hash != head_hash from /ledger/head")

    # --- status.json cross-check -------------------------------------------
    hc = status["honest_counts"]
    if hc["ledger_seq"] != head_seq:
        failures.append(
            f"status.json honest_counts.ledger_seq={hc['ledger_seq']} "
            f"!= head_seq={head_seq}")
    if hc != head["honest_counts"]:
        failures.append("status.json honest_counts != ledger/head "
                        "honest_counts")

    # --- ASNB/3 vectors ------------------------------------------------------
    single = fetch_json(f"{BASE}/anu28/api/vector.json")["vector"]
    tv = fetch_json(f"{BASE}/challenge/test-vectors.json")
    vectors = [("published vector (anu28)", single)]
    vectors += [(f"challenge-001 valid vector seq {v['seq']}", v)
                for v in tv["valid_vectors"]]
    asnb_ok = 0
    for name, v in vectors:
        problems = check_asnb_vector(v)
        if problems:
            failures.append(f"ASNB/3 {name}: " + "; ".join(problems))
        else:
            asnb_ok += 1
    # Published tamper vector must be INVALID under the same formulas.
    tamper = tv["tamper_vector"]
    hdr = tamper["envelope"].split("\n")[0]
    t_payload = tamper["envelope"].split("\n")[1]
    fields = dict(p.split("=", 1) for p in hdr.split(" ")[1:])
    t_vec = {"glyph": fields["glyph"], "hz": int(fields["hz"]),
             "seq": int(fields["seq"]), "prev": fields["prev"],
             "seal": fields["seal"], "payload": t_payload}
    tamper_rejected = bool(check_asnb_vector(t_vec))
    if not tamper_rejected:
        failures.append("ASNB/3 published tamper vector was NOT rejected")

    # --- receipt -------------------------------------------------------------
    lines.append("ASIN-HHC ZERO-WALLET VERIFICATION RECEIPT")
    lines.append(f"source: {BASE} (public GETs only; no wallet, no keys, "
                 f"no signup)")
    if selftest:
        lines.append(f"MODE: --selftest NEGATIVE CONTROL "
                     f"(1 byte flipped in fetched entry seq {mutated_seq} "
                     f"payload, in memory only)")
    lines.append(f"ledger head: seq={head_seq} head_hash={head_hash}")
    lines.append(f"ledger entries fetched: {len(entries)} "
                 f"(seq {seqs[0]}..{seqs[-1]})" if seqs else
                 "ledger entries fetched: 0")
    lines.append(f"prev_hash linkage: {len(entries) - 1} links checked, "
                 f"{len(linkage_breaks)} breaks")
    lines.append(f"v1 hash recompute (pinned canon): {v1_checked} entries "
                 f"checked, {len(hash_mismatches)} mismatches")
    lines.append(f"v0-compat legacy entries (seq 1-{v0_checked}): "
                 f"linkage verified, hash recompute NOT claimed "
                 f"(disclosed legacy segment)")
    lines.append(f"status.json cross-check: ledger_seq={hc['ledger_seq']}, "
                 f"settled={hc['settled']}, sales={hc['sales']}, "
                 f"quest_004_slots={hc['quest_004_slots']}")
    lines.append(f"ASNB/3 vectors: {asnb_ok}/{len(vectors)} valid vectors "
                 f"recomputed (hz + seal match)")
    lines.append(f"ASNB/3 tamper vector: "
                 f"{'rejected as INVALID (expected)' if tamper_rejected else 'NOT rejected (unexpected)'}")
    lines.append("bounds: ASNB/3 seal = unkeyed tamper-evidence only; "
                 "hz = checksum/addressing value; no identity, payload-"
                 "truth, or delivery claim is checked or made")
    if failures:
        for f in failures:
            lines.append(f"FAILURE: {f}")
        lines.append("RESULT: FAIL")
    else:
        lines.append("RESULT: PASS")
    print("\n".join(lines))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
