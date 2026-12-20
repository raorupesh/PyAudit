#!/usr/bin/env sh
# Re-render every Mermaid source in docs/diagrams/ to a PNG in docs/images/.
#
# Requires Node.js. Usage (from the repo root):
#   sh scripts/render-diagrams.sh
#
# The .mmd files are the source of truth: edit those, then re-run this script
# and commit both the .mmd change and the regenerated PNG in the same commit.
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/docs/diagrams"
OUT="$ROOT/docs/images"
MMDC="${MMDC:-npx -y @mermaid-js/mermaid-cli}"

mkdir -p "$OUT"
for src in "$SRC"/*.mmd; do
  name="$(basename "$src" .mmd)"
  echo "rendering $name"
  $MMDC -i "$src" -o "$OUT/$name.png" -c "$SRC/mermaid.config.json" -b white -s 2 ${PUPPETEER_CONFIG:+-p "$PUPPETEER_CONFIG"}
done
