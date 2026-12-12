#!/usr/bin/env python3
"""asin-hhc-verify — verify the public ASIN-HHC ledger from CI. Don't trust, recompute.

Stdlib only, no credentials, read-only GETs against public endpoints:
  {base}/ledger/head        lightweight head summary (seq, hash, entry count)
  {base}/ledger             full public ledger (optional replay)
  {base}/checkpoint/status  service-witness verdict + witnessed head

Checks (any failure => exit 1):
  * head is well-formed (positive seq, 64-hex hash, entry_count == head_seq)
  * optional pinned expected head seq/hash match the live head
  * checkpoint verdict is OK, not stale, and witnesses the same head hash
    (downgrade to a warning with --no-fail-on-checkpoint)
  * replay (default on): seqs contiguous from 1, every prev_hash links to the
    previous entry's hash, every v1-canon hash recomputes as
    sha256(json.dumps({ts,actor,kind,payload,prev_hash}, sort_keys=True,
    separators=(',',':'), ensure_ascii=True)), and the replayed head matches
    /ledger/head. Disclosed v0-compat entries predate the pinned v1 canon:
    linkage is verified, hashes are counted and reported, not recomputed.
    An unknown canon value fails — unverifiable is not verified.

In GitHub Actions it also writes step outputs ($GITHUB_OUTPUT) and a job
summary ($GITHUB_STEP_SUMMARY), including a badge-markdown output.
Locally it just prints the same report. Exit 0 = verified, 1 = mismatch,
2 = usage/config error.
"""
import argparse
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

HEX64 = re.compile(r"^[0-9a-f]{64}$")
USER_AGENT = "asin-hhc-verify/1.0 (+https://github.com/dbottrader/asinmcp)"


def fetch_json(url, attempts=3):
    """GET JSON with retries and length validation.

    urllib is primary. Some egress proxies truncate large urllib responses
    while curl succeeds, so after urllib retries are exhausted we fall back
    to curl (present on GitHub-hosted runners) when available. Either way
    the bytes must parse as JSON before they are trusted.
    """
    last = None
    for _ in range(attempts):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                declared = resp.headers.get("Content-Length")
                if declared is not None and resp.headers.get(
                        "Content-Encoding") != "gzip" and len(body) != int(declared):
                    raise IOError(
                        f"truncated response: {len(body)} of {declared} bytes")
            return json.loads(body.decode("utf-8"))
        except Exception as exc:  # retry transient network truncation
            last = exc
    curl = shutil.which("curl")
    if curl:
        print(f"note: urllib failed for {url} ({last}); retrying with curl",
              file=sys.stderr)
        proc = subprocess.run(
            [curl, "--fail", "--silent", "--show-error", "--location",
             "--max-time", "60", "--user-agent", USER_AGENT, url],
            capture_output=True, timeout=90)
        if proc.returncode == 0:
            return json.loads(proc.stdout.decode("utf-8"))
        raise IOError(f"curl failed for {url}: "
                      f"{proc.stderr.decode('utf-8', 'replace').strip()}")
    raise last


def entry_hash(entry):
    canon = json.dumps(
        {k: entry[k] for k in ("ts", "actor", "kind", "payload", "prev_hash")},
        sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canon.encode()).hexdigest()


def replay(entries):
    """Return (stats dict, failures list) for a full ledger entry list."""
    failures = []
    stats = {"checked": 0, "link_ok": 0, "v1_checked": 0, "v1_ok": 0,
             "v0_compat": 0}
    prev_hash = "0" * 64
    for i, entry in enumerate(entries):
        seq = i + 1
        stats["checked"] += 1
        if entry.get("seq") != seq:
            failures.append(f"seq gap: expected {seq}, found {entry.get('seq')!r}")
            # Resync on the entry's own hash so later linkage is still checked.
            prev_hash = entry.get("hash", prev_hash)
            continue
        if entry.get("prev_hash") == prev_hash:
            stats["link_ok"] += 1
        else:
            failures.append(f"seq {seq}: prev_hash linkage broken")
        canon = entry.get("canon")
        if canon == "v1":
            stats["v1_checked"] += 1
            try:
                if entry_hash(entry) == entry.get("hash"):
                    stats["v1_ok"] += 1
                else:
                    failures.append(f"seq {seq}: v1 hash mismatch")
            except (KeyError, TypeError) as exc:
                failures.append(f"seq {seq}: cannot recompute hash ({exc})")
        elif canon == "v0-compat":
            stats["v0_compat"] += 1
        else:
            failures.append(f"seq {seq}: unknown canon {canon!r} (unverifiable)")
        if not HEX64.match(str(entry.get("hash", ""))):
            failures.append(f"seq {seq}: hash is not 64-hex")
        prev_hash = entry.get("hash", prev_hash)
    return stats, failures


def badge_markdown(ok, head_seq, base):
    if ok:
        label = f"verified%20seq%20{head_seq}" if head_seq else "verified"
        color = "brightgreen"
    else:
        label, color = "verification%20failed", "red"
    img = f"https://img.shields.io/badge/ASIN--HHC%20ledger-{label}-{color}"
    return f"[![ASIN-HHC ledger]({img})]({base}/passport/ledger)"


def env_bool(name, default):
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url",
                        default=os.environ.get("ASIN_BASE_URL",
                                               "https://asin-hhc.org"))
    parser.add_argument("--replay", dest="replay", action="store_true",
                        default=env_bool("ASIN_REPLAY", True),
                        help="replay the full ledger (default)")
    parser.add_argument("--no-replay", dest="replay", action="store_false",
                        help="head + checkpoint only (fast, weaker)")
    parser.add_argument("--expected-head-hash",
                        default=os.environ.get("ASIN_EXPECTED_HEAD_HASH", ""))
    parser.add_argument("--expected-head-seq", type=int,
                        default=int(os.environ["ASIN_EXPECTED_HEAD_SEQ"])
                        if os.environ.get("ASIN_EXPECTED_HEAD_SEQ") else None)
    parser.add_argument("--fail-on-checkpoint", dest="fail_on_checkpoint",
                        action="store_true",
                        default=env_bool("ASIN_FAIL_ON_CHECKPOINT", True))
    parser.add_argument("--no-fail-on-checkpoint", dest="fail_on_checkpoint",
                        action="store_false",
                        help="checkpoint problems warn instead of failing")
    parser.add_argument("--json", action="store_true",
                        help="print the machine-readable result as JSON")
    args = parser.parse_args(argv)

    base = args.base_url.rstrip("/")
    parsed = urllib.parse.urlparse(base)
    if parsed.scheme != "https" and parsed.hostname not in (
            "localhost", "127.0.0.1", "::1"):
        print(f"error: --base-url must be https (got {base!r})", file=sys.stderr)
        return 2
    expected_hash = args.expected_head_hash.strip().lower()
    if expected_hash and not HEX64.match(expected_hash):
        print("error: --expected-head-hash must be 64 hex chars", file=sys.stderr)
        return 2

    failures, warnings, checks = [], [], []

    def check(name, ok, detail, hard=True):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            (failures if hard else warnings).append(f"{name}: {detail}")
        return ok

    head, checkpoint, stats = {}, {}, None
    try:
        head = fetch_json(f"{base}/ledger/head")
    except Exception as exc:
        check("ledger head fetch", False, f"GET {base}/ledger/head failed: {exc}")

    head_seq = head.get("head_seq")
    head_hash = str(head.get("head_hash", "")).lower()
    entry_count = head.get("entry_count")
    if head:
        check("ledger head well-formed",
              isinstance(head_seq, int) and head_seq > 0
              and bool(HEX64.match(head_hash)) and entry_count == head_seq,
              f"head_seq={head_seq} entry_count={entry_count} "
              f"head_hash={head_hash or '(missing)'}")
        if expected_hash:
            check("pinned head hash", head_hash == expected_hash,
                  f"live {head_hash} vs pinned {expected_hash}")
        if args.expected_head_seq is not None:
            check("pinned head seq", head_seq == args.expected_head_seq,
                  f"live {head_seq} vs pinned {args.expected_head_seq}")

    try:
        checkpoint = fetch_json(f"{base}/checkpoint/status")
    except Exception as exc:
        check("checkpoint fetch", False,
              f"GET {base}/checkpoint/status failed: {exc}",
              hard=args.fail_on_checkpoint)
    if checkpoint:
        verdict = checkpoint.get("verdict")
        age, stale = checkpoint.get("age_seconds"), checkpoint.get(
            "stale_after_seconds")
        fresh = isinstance(age, (int, float)) and isinstance(
            stale, (int, float)) and age <= stale
        check("checkpoint verdict", verdict == "OK" and fresh,
              f"verdict={verdict} age_seconds={age} stale_after_seconds={stale}",
              hard=args.fail_on_checkpoint)
        if head_hash:
            check("checkpoint witnesses head",
                  str(checkpoint.get("mesh_head", "")).lower() == head_hash
                  and checkpoint.get("mesh_seq") == head_seq,
                  f"checkpoint mesh_seq={checkpoint.get('mesh_seq')} "
                  f"mesh_head={checkpoint.get('mesh_head')} vs head "
                  f"seq={head_seq} hash={head_hash}",
                  hard=args.fail_on_checkpoint)

    if args.replay:
        try:
            ledger = fetch_json(f"{base}/ledger")
            entries = ledger["entries"]
        except Exception as exc:
            check("ledger fetch", False, f"GET {base}/ledger failed: {exc}")
            entries = None
        if entries is not None:
            stats, replay_failures = replay(entries)
            check("ledger replay linkage + v1 hashes", not replay_failures,
                  f"{stats['checked']} entries, prev_hash linkage "
                  f"{stats['link_ok']}/{stats['checked']}, v1 hashes "
                  f"recomputed {stats['v1_ok']}/{stats['v1_checked']}, "
                  f"{stats['v0_compat']} disclosed v0-compat (linkage only)"
                  + ("" if not replay_failures else
                     "; first failures: " + "; ".join(replay_failures[:5])))
            last = entries[-1] if entries else {}
            check("replayed head matches /ledger/head",
                  ledger.get("head_seq") == head_seq
                  and str(ledger.get("head_hash", "")).lower() == head_hash
                  and ledger.get("entry_count") == entry_count
                  and last.get("seq") == head_seq
                  and str(last.get("hash", "")).lower() == head_hash,
                  f"ledger head_seq={ledger.get('head_seq')} "
                  f"head_hash={ledger.get('head_hash')} vs /ledger/head "
                  f"seq={head_seq} hash={head_hash}")

    ok = not failures
    badge = badge_markdown(ok, head_seq, base)
    result = {
        "verified": ok, "base_url": base, "head_seq": head_seq,
        "head_hash": head_hash or None, "entry_count": entry_count,
        "checkpoint_verdict": checkpoint.get("verdict"),
        "replay": stats, "checks": checks,
        "failures": failures, "warnings": warnings, "badge_markdown": badge,
    }

    lines = [f"ASIN-HHC ledger verification: {'PASS' if ok else 'FAIL'}",
             f"head: seq={head_seq} hash={head_hash or '(unknown)'} "
             f"entries={entry_count}"]
    for c in checks:
        lines.append(f"  [{'ok' if c['ok'] else 'FAIL'}] {c['name']} — {c['detail']}")
    for w in warnings:
        lines.append(f"  [warn] {w}")
    lines.append(f"badge: {badge}")
    print("\n".join(lines))
    if args.json:
        print(json.dumps(result, indent=2))

    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as fh:
            fh.write(f"verified={'true' if ok else 'false'}\n")
            fh.write(f"head-seq={head_seq if head_seq is not None else ''}\n")
            fh.write(f"head-hash={head_hash}\n")
            fh.write(f"entry-count={entry_count if entry_count is not None else ''}\n")
            fh.write(f"checkpoint-verdict={checkpoint.get('verdict') or ''}\n")
            fh.write(f"badge-markdown={badge}\n")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        rows = "\n".join(
            f"| {'✅' if c['ok'] else '❌'} {c['name']} | {c['detail']} |"
            for c in checks)
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write(
                f"## ASIN-HHC ledger verification: "
                f"{'✅ PASS' if ok else '❌ FAIL'}\n\n{badge}\n\n"
                f"- Head: seq `{head_seq}`, hash `{head_hash or '(unknown)'}`\n"
                f"- Entries: `{entry_count}` · Checkpoint: "
                f"`{checkpoint.get('verdict')}`\n"
                f"- Ledger: {base}/passport/ledger · "
                f"Head JSON: {base}/ledger/head\n\n"
                f"| Check | Detail |\n|---|---|\n{rows}\n")
            if warnings:
                fh.write("\nWarnings:\n" + "".join(
                    f"- {w}\n" for w in warnings))

    if failures:
        for failure in failures:
            print(f"::error::asin-hhc-verify: {failure}" if output_path
                  else f"FAIL: {failure}", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
