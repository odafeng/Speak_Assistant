#!/usr/bin/env bash
# render.sh — Render a Quarto talk to Reveal.js HTML + PDF handout.
#
# Usage:
#   bash render.sh talk.qmd                 # HTML slides only
#   bash render.sh talk.qmd --pdf           # HTML + PDF handout
#   bash render.sh talk.qmd --with-audio    # embed narration (requires audio/ dir)

set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: bash render.sh <talk.qmd> [--pdf] [--with-audio]"
  exit 1
fi

QMD="$1"
shift

if [[ ! -f "$QMD" ]]; then
  echo "Error: $QMD not found"
  exit 1
fi

WITH_PDF=false
WITH_AUDIO=false
for arg in "$@"; do
  case "$arg" in
    --pdf) WITH_PDF=true ;;
    --with-audio) WITH_AUDIO=true ;;
    *) echo "Unknown flag: $arg"; exit 1 ;;
  esac
done

# Check quarto is installed
if ! command -v quarto >/dev/null 2>&1; then
  echo "Error: quarto not installed. Install from https://quarto.org/docs/get-started/"
  exit 1
fi

TALK_DIR="$(dirname "$(realpath "$QMD")")"
cd "$TALK_DIR"

echo "→ Rendering $QMD to Reveal.js HTML..."
quarto render "$(basename "$QMD")" --to revealjs

if $WITH_PDF; then
  echo "→ Rendering $QMD to PDF handout..."
  quarto render "$(basename "$QMD")" --to pdf || {
    echo "PDF render failed. Check that tinytex is installed: quarto install tinytex"
    exit 1
  }
fi

if $WITH_AUDIO; then
  AUDIO_DIR="$TALK_DIR/audio"
  if [[ ! -d "$AUDIO_DIR" ]]; then
    echo "Warning: audio/ directory not found. Run narrate.py first."
    exit 1
  fi

  HTML_OUT="${QMD%.qmd}.html"
  CONFIG_SNIPPET="$(dirname "$(realpath "$0")")/../assets/reveal_audio_config.html"

  if [[ ! -f "$CONFIG_SNIPPET" ]]; then
    echo "Warning: audio config snippet not found at $CONFIG_SNIPPET"
    echo "  → Skipping audio-slideshow injection."
  else
    echo "→ Injecting Reveal.js audio-slideshow plugin into $HTML_OUT..."
    # Insert snippet before </body>
    python3 -c "
import sys
from pathlib import Path
html_path = Path('$HTML_OUT')
snippet = Path('$CONFIG_SNIPPET').read_text()
content = html_path.read_text()
if 'audio-slideshow' in content:
    print('  (already injected)')
else:
    content = content.replace('</body>', snippet + '\n</body>')
    html_path.write_text(content)
    print('  ✓ injected')
"
  fi
fi

echo "✓ Render complete. Output in $(realpath .)/_site (or local HTML)."
