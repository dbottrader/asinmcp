#!/usr/bin/env bash
# OpenClaw Marketplace Tracker — one-command home install.
#
#   ./install.sh [--target DIR] [--ram-gb N]
#
# Copies the tracker into the target dir (default ~/openclaw-marketplace),
# verifies the receipt hash chain (install FAILS if the chain does not
# verify), regenerates HANDOFF.md from the sealed state, and prints the
# RAM-based local-model pick. Stdlib only. No secrets. Does not install
# Ollama — it prints the pull line for the chosen model as guidance.
set -euo pipefail

TARGET="$HOME/openclaw-marketplace"
RAM_OVERRIDE=""

while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET="$2"; shift 2 ;;
    --ram-gb) RAM_OVERRIDE="$2"; shift 2 ;;
    -h|--help)
      echo "usage: install.sh [--target DIR] [--ram-gb N]"
      exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# --- python3 is the only hard dependency -----------------------------------
if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found. Install Python 3 and re-run." >&2
  exit 1
fi

# --- detect total RAM (whole GB) -------------------------------------------
RAM_GB=""
if [ -n "$RAM_OVERRIDE" ]; then
  RAM_GB="$RAM_OVERRIDE"
elif [ -r /proc/meminfo ]; then
  KB="$(awk '/^MemTotal:/ {print $2}' /proc/meminfo)"
  [ -n "$KB" ] && RAM_GB=$(( KB / 1024 / 1024 ))
elif command -v sysctl >/dev/null 2>&1; then
  BYTES="$(sysctl -n hw.memsize 2>/dev/null || true)"
  [ -n "$BYTES" ] && RAM_GB=$(( BYTES / 1024 / 1024 / 1024 ))
fi
if [ -z "$RAM_GB" ]; then
  echo "WARNING: could not detect RAM; assuming under 6 GB (safest tier)."
  echo "         Re-run with --ram-gb N if the machine has more."
  RAM_GB=4
fi

# --- model tier --------------------------------------------------------------
# RAM            Model pick (examples — swap freely within the tier)
# under 6 GB     3b-class            llama3.2:3b
# 6 GB-class     8b CEILING (quant)  qwen3:8b   <- never promise 14b here
# 12-16 GB       8b comfortable      qwen3:8b
# 24 GB+         14b becomes option  qwen3:14b
if [ "$RAM_GB" -lt 6 ]; then
  TIER="under 6 GB — 3b-class"
  MODEL="llama3.2:3b"
elif [ "$RAM_GB" -lt 12 ]; then
  TIER="6 GB-class — 8b is the ceiling (quantized); 14b is NOT promised on this class"
  MODEL="qwen3:8b"
elif [ "$RAM_GB" -lt 24 ]; then
  TIER="12-16 GB class — 8b comfortable"
  MODEL="qwen3:8b"
else
  TIER="24 GB+ — 14b becomes an option"
  MODEL="qwen3:14b"
fi

echo "OpenClaw Marketplace Tracker — install"
echo "  target : $TARGET"
echo "  RAM    : ${RAM_GB} GB"
echo "  tier   : $TIER"
echo "  model  : $MODEL (example pick — swappable within the tier)"

# --- copy the payload --------------------------------------------------------
mkdir -p "$TARGET/receipts" "$TARGET/seals"
for f in tracker.py AGENT.md deals.json projects.md digest-prompt.md HANDOFF.md; do
  cp "$SRC_DIR/$f" "$TARGET/$f"
done
cp "$SRC_DIR"/seals/*.json "$TARGET/seals/" 2>/dev/null || true
cp "$SRC_DIR"/receipts/*.md "$TARGET/receipts/" 2>/dev/null || true
chmod +x "$TARGET/tracker.py"

# --- verify before trust -----------------------------------------------------
echo "Verifying receipt chain..."
if ! ( cd "$TARGET" && python3 tracker.py verify ); then
  echo "ERROR: receipt chain does NOT verify. Install aborted —" >&2
  echo "       do not trust the deal state in $TARGET." >&2
  exit 1
fi

# --- regenerate the cold-start handoff from the sealed state -----------------
( cd "$TARGET" && python3 tracker.py handoff )

# --- model guidance (nothing installed for you) -------------------------------
echo ""
echo "Model setup (guidance only — nothing was installed):"
if ! command -v ollama >/dev/null 2>&1; then
  echo "  Ollama not found. Official install line:"
  echo "    curl -fsSL https://ollama.com/install.sh | sh"
fi
echo "  Pull the chosen model:"
echo "    ollama pull $MODEL"
echo ""
echo "Done. Tracker lives in $TARGET — start with HANDOFF.md there."
echo "Rule: verify before trust. Never invent a reply, price, or date;"
echo "every claim traces to a receipt."
