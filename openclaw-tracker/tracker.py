#!/usr/bin/env python3
"""Marketplace Tracker — stdlib-only helper (our way: receipts, not vibes).

Commands:
  python3 tracker.py digest            Daily digest from deals.json
  python3 tracker.py log <deal-id> <field=value>... --source "<pasted text>"
                                       Update a deal + append a hash-chained receipt
  python3 tracker.py verify            Re-verify the receipt hash chain

Receipts live in receipts/YYYY-MM-DD.md, one block per update:
  ## <iso timestamp> · <deal-id>
  prev_hash: <sha256 of previous receipt block, or GENESIS>
  hash: <sha256 of (prev_hash + timestamp + deal-id + changes + source)>
  source_sha256: <sha256 of the pasted source text>
  changes: field: old -> new; ...
  source: <the pasted text, verbatim>

Nothing here invents data: log only records what --source contains plus
the explicit field=value pairs the caller passes.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEALS = ROOT / "deals.json"
RECEIPTS = ROOT / "receipts"


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def load_deals():
    return json.loads(DEALS.read_text(encoding="utf-8"))


def save_deals(deals):
    DEALS.write_text(json.dumps(deals, indent=2) + "\n", encoding="utf-8")


def receipt_files():
    return sorted(RECEIPTS.glob("*.md"))


def last_hash() -> str:
    """Hash of the most recent receipt block across all receipt files."""
    for path in reversed(receipt_files()):
        text = path.read_text(encoding="utf-8")
        for line in reversed(text.splitlines()):
            if line.startswith("hash: "):
                return line.split("hash: ", 1)[1].strip()
    return "GENESIS"


def cmd_log(args):
    if len(args) < 2 or "--source" not in args:
        print("usage: tracker.py log <deal-id> <field=value>... --source \"<pasted text>\"")
        return 2
    deal_id = args[0]
    src_idx = args.index("--source")
    pairs = args[1:src_idx]
    source = args[src_idx + 1] if src_idx + 1 < len(args) else ""
    deals = load_deals()
    deal = next((d for d in deals if d["id"] == deal_id), None)
    if deal is None:
        print(f"no deal with id {deal_id}")
        return 1
    changes = []
    for pair in pairs:
        field, _, value = pair.partition("=")
        if field not in deal:
            print(f"unknown field: {field}")
            return 1
        old = deal[field]
        if field in ("target_price", "listed_price"):
            value = float(value) if "." in value else int(value)
        deal[field] = value
        changes.append(f"{field}: {old} -> {value}")
    save_deals(deals)
    ts = now_iso()
    prev = last_hash()
    src_hash = hashlib.sha256(source.encode("utf-8")).hexdigest()
    payload = prev + ts + deal_id + "; ".join(changes) + source
    block_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    RECEIPTS.mkdir(exist_ok=True)
    day_file = RECEIPTS / f"{ts[:10]}.md"
    block = (
        f"\n## {ts} · {deal_id}\n"
        f"prev_hash: {prev}\n"
        f"hash: {block_hash}\n"
        f"source_sha256: {src_hash}\n"
        f"changes: {'; '.join(changes) if changes else '(none)'}\n"
        f"source: {source}\n"
    )
    with day_file.open("a", encoding="utf-8") as fh:
        fh.write(block)
    print(f"logged {deal_id}: {'; '.join(changes) if changes else 'no field changes'}")
    print(f"receipt hash: {block_hash}")
    return 0


def cmd_verify():
    prev = "GENESIS"
    count = 0
    for path in receipt_files():
        blocks = path.read_text(encoding="utf-8").split("\n## ")
        for raw in blocks[1:]:
            lines = ("## " + raw).splitlines()
            ts_deal = lines[0][3:]
            ts, _, deal_id = ts_deal.partition(" · ")
            fields = {}
            for line in lines[1:]:
                if ": " in line:
                    k, v = line.split(": ", 1)
                    fields[k] = v
            if fields.get("prev_hash") != prev:
                print(f"BROKEN CHAIN at {path.name} {ts}: prev_hash mismatch")
                return 1
            payload = prev + ts + deal_id + ("" if fields.get("changes") == "(none)" else fields.get("changes", "")) + fields.get("source", "")
            # Note: changes string in payload uses '; ' join, matching cmd_log.
            expect = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            if expect != fields.get("hash"):
                print(f"HASH MISMATCH at {path.name} {ts}")
                return 1
            prev = fields["hash"]
            count += 1
    print(f"chain OK: {count} receipts verified, head {prev[:16]}...")
    return 0


def cmd_digest():
    deals = load_deals()
    now = datetime.now(timezone.utc).astimezone()
    stale, under, follow = [], [], []
    for d in deals:
        if d["status"] in ("watching", "negotiating"):
            quiet = None
            if d.get("last_reply_at"):
                try:
                    last = datetime.fromisoformat(d["last_reply_at"])
                    quiet = (now - last).total_seconds() / 3600.0
                except ValueError:
                    quiet = None
            if quiet is None or quiet > 48:
                stale.append(d)
            if d["status"] == "negotiating" and (quiet is None or quiet > 48):
                follow.append(d)
        if d.get("listed_price") and d["target_price"] and 0 < d["listed_price"] <= d["target_price"]:
            under.append(d)
    print(f"Marketplace digest — {now.strftime('%Y-%m-%d %H:%M %Z')}")
    print(f"\nStale (no reply >48h or none logged): {len(stale)}")
    for d in stale:
        print(f"  - [{d['project']}] {d['item']} — seller '{d['seller'] or 'unknown'}', listed {d['listed_price'] or 'n/a'}")
    print(f"\nUnder target: {len(under)}")
    for d in under:
        print(f"  - {d['item']} — listed {d['listed_price']} vs target {d['target_price']} ({d['url'] or 'no url logged'})")
    print(f"\nFollow-ups due: {len(follow)}")
    for d in follow:
        print(f"  - {d['item']} — negotiating, gone quiet")
    if not (stale or under or follow):
        print("\nNothing needs attention.")
    return 0


def cmd_seal():
    """Export a session seal: a compact, carry-able snapshot any fresh
    agent (or human) can use to resume this tracker cold. The seal names
    the deals state and the receipt-chain head; its own hash is printed
    so the carrier can prove the seal wasn't altered in transit."""
    deals = load_deals()
    head = last_hash()
    ts = now_iso()
    seal = {
        "kind": "marketplace-tracker-seal",
        "created_at": ts,
        "deals_sha256": hashlib.sha256(DEALS.read_bytes()).hexdigest(),
        "receipt_chain_head": head,
        "deals": [
            {
                "id": d["id"], "item": d["item"], "project": d["project"],
                "status": d["status"], "listed_price": d["listed_price"],
                "target_price": d["target_price"], "seller": d["seller"],
                "last_reply_at": d["last_reply_at"],
            }
            for d in deals
        ],
    }
    body = json.dumps(seal, indent=2, sort_keys=True)
    seal["seal_sha256"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
    out_dir = ROOT / "seals"
    out_dir.mkdir(exist_ok=True)
    stamp = ts[:10] + "-" + ts[11:19].replace(":", "")
    out = out_dir / f"seal-{stamp}.json"
    out.write_text(json.dumps(seal, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"seal written: {out.name}")
    print(f"seal_sha256: {seal['seal_sha256']}")
    print(f"chain head: {head[:16]}... · deals: {len(deals)}")
    return 0


def cmd_handoff():
    """Regenerate HANDOFF.md: the cold-start brief for the next agent."""
    deals = load_deals()
    head = last_hash()
    open_deals = [d for d in deals if d["status"] in ("watching", "negotiating")]
    lines = [
        "# HANDOFF — Marketplace Tracker",
        "",
        f"Generated: {now_iso()}",
        f"Receipt chain head: {head}",
        f"Open deals: {len(open_deals)} of {len(deals)}",
        "",
        "## Resume protocol",
        "1. Read AGENT.md — the CP8 rule binds you: decipher, don't speculate.",
        "2. Run `python3 tracker.py verify` — the receipt chain must check out",
        "   before you trust any state in deals.json.",
        "3. Run `python3 tracker.py digest` for today's picture.",
        "4. Never invent a seller reply, price, or date. Unknown stays empty.",
        "",
        "## Open deals",
    ]
    for d in open_deals:
        lines.append(
            f"- {d['id']} · {d['item']} [{d['project']}] — {d['status']}, "
            f"listed {d['listed_price'] or 'n/a'} vs target {d['target_price']}, "
            f"seller '{d['seller'] or 'unknown'}'"
        )
    if not open_deals:
        lines.append("- (none)")
    lines += ["", "Money moves are the human's alone: only Dennis sets status=bought.", ""]
    (ROOT / "HANDOFF.md").write_text("\n".join(lines), encoding="utf-8")
    print("HANDOFF.md regenerated")
    return 0


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    cmd = sys.argv[1]
    if cmd == "digest":
        return cmd_digest()
    if cmd == "log":
        return cmd_log(sys.argv[2:])
    if cmd == "verify":
        return cmd_verify()
    if cmd == "seal":
        return cmd_seal()
    if cmd == "handoff":
        return cmd_handoff()
    print(f"unknown command: {cmd}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
