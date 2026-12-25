#!/usr/bin/env bash
# Patch the latest Discord Phoenix build via DiscordPhoenixPatcher, then bypass build expiry.
set -euo pipefail

PATCHER_DIR="${1:-$HOME/DiscordPhoenixPatcher}"
BYPASS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$PATCHER_DIR"
pnpm patch-desktop --force

latest="$(find "$PATCHER_DIR" -maxdepth 1 -type d -name 'discord-phoenix-*' -printf '%T@ %p\n' \
  | sort -nr | head -n1 | cut -d' ' -f2-)"
if [[ -z "$latest" ]]; then
  echo "No discord-phoenix-* output directory found in $PATCHER_DIR" >&2
  exit 1
fi

python3 "$BYPASS_DIR/bypass.py" "$latest"
