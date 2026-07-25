#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
DIAGRAM_DIR="$PROJECT_ROOT/docs/harness/diagrams"
SOURCE="$DIAGRAM_DIR/harness-v2-flow.drawio.xml"
SVG_OUTPUT="$DIAGRAM_DIR/harness-v2-flow.svg"
PNG_OUTPUT="$DIAGRAM_DIR/harness-v2-flow.png"

if [[ -n "${DRAWIO_BIN:-}" ]]; then
  DRAWIO="$DRAWIO_BIN"
elif command -v drawio >/dev/null 2>&1; then
  DRAWIO="$(command -v drawio)"
elif [[ -x "/Applications/draw.io.app/Contents/MacOS/draw.io" ]]; then
  DRAWIO="/Applications/draw.io.app/Contents/MacOS/draw.io"
else
  echo "draw.io CLI not found. Set DRAWIO_BIN to its executable path." >&2
  exit 1
fi

"$DRAWIO" \
  --export \
  --format svg \
  --embed-diagram \
  --output "$SVG_OUTPUT" \
  "$SOURCE"

"$DRAWIO" \
  --export \
  --format png \
  --scale 1.5 \
  --output "$PNG_OUTPUT" \
  "$SOURCE"

echo "Exported:"
echo "  $SVG_OUTPUT"
echo "  $PNG_OUTPUT"

