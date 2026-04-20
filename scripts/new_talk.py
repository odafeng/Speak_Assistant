#!/usr/bin/env python3
"""
new_talk.py — Bootstrap a new talk folder.

Usage:
    python new_talk.py "Robotic TME SDI" [--dir ~/talks]

Creates:
    <talks_dir>/<slugified_name>/
    ├── sources/
    ├── figures/
    ├── audio/
    ├── talk.qmd          (copied from references/quarto-template.qmd)
    └── references.bib    (empty)
"""

from __future__ import annotations
import argparse
import re
import shutil
from pathlib import Path


def slugify(name: str) -> str:
    """Convert 'Robotic TME SDI' to 'robotic-tme-sdi'."""
    slug = re.sub(r"[^\w\s-]", "", name).strip().lower()
    slug = re.sub(r"[-\s]+", "-", slug)
    return slug or "talk"


def main():
    ap = argparse.ArgumentParser(description="Bootstrap a new talk folder.")
    ap.add_argument("name", help="Talk name (e.g., 'Robotic TME SDI')")
    ap.add_argument("--dir", default=".", help="Parent directory (default: cwd)")
    ap.add_argument("--author", default="Shih-Feng Huang, MD", help="Author for YAML frontmatter")
    ap.add_argument("--institute", default="Kaohsiung Veterans General Hospital",
                    help="Institute for YAML frontmatter")
    args = ap.parse_args()

    script_dir = Path(__file__).resolve().parent
    skill_root = script_dir.parent
    template_path = skill_root / "references" / "quarto-template.qmd"

    if not template_path.exists():
        print(f"Error: template not found at {template_path}")
        return 1

    slug = slugify(args.name)
    parent = Path(args.dir).expanduser().resolve()
    talk_dir = parent / slug

    if talk_dir.exists():
        print(f"Error: {talk_dir} already exists. Choose a different name or delete first.")
        return 1

    # Create structure
    talk_dir.mkdir(parents=True)
    (talk_dir / "sources").mkdir()
    (talk_dir / "figures").mkdir()
    (talk_dir / "audio").mkdir()
    (talk_dir / "frames").mkdir()

    # Copy template with basic substitutions
    template_content = template_path.read_text(encoding="utf-8")
    from datetime import date
    substituted = (template_content
                   .replace("{{TITLE}}", args.name)
                   .replace("{{SUBTITLE}}", "")
                   .replace("{{DATE}}", date.today().isoformat())
                   .replace("{{FOOTER}}", args.institute))
    # Also substitute author/institute from frontmatter defaults
    substituted = re.sub(r'^author:.*$', f'author: "{args.author}"', substituted, flags=re.MULTILINE)
    substituted = re.sub(r'^institute:.*$', f'institute: "{args.institute}"', substituted, flags=re.MULTILINE)

    (talk_dir / "talk.qmd").write_text(substituted, encoding="utf-8")
    (talk_dir / "references.bib").write_text("% BibTeX entries go here\n", encoding="utf-8")

    # README with next steps
    readme = f"""# {args.name}

## Workflow

1. **Drop sources** into `sources/` — PDFs, notes, CSV files
2. **Edit** `talk.qmd` — structure the deck, add speaker notes
3. **Add citations** to `references.bib` (or ask Claude to fetch from PubMed MCP)
4. **Validate** timing:
   ```
   python <skill>/scripts/check_timing.py talk.qmd
   ```
5. **Render** slides:
   ```
   bash <skill>/scripts/render.sh talk.qmd
   ```
6. **Narrate** (Phase 7):
   ```
   python <skill>/scripts/narrate.py talk.qmd
   python <skill>/scripts/stitch_audio.py audio/
   ```

## Placeholders

Replace `FIGURE_PLACEHOLDER:` lines with real figures (`figures/foo.png`) when
the real analysis is ready.

## Script

Speaker notes go inside `::: {{.notes}}` blocks. Word count drives timing.
"""
    (talk_dir / "README.md").write_text(readme, encoding="utf-8")

    print(f"✓ Created talk folder: {talk_dir}")
    print(f"  ├── sources/      (drop your PDFs/images here)")
    print(f"  ├── figures/      (real figures go here later)")
    print(f"  ├── audio/        (narration MP3s will land here)")
    print(f"  ├── frames/      (PPTX exported PNGs for video)")
    print(f"  ├── talk.qmd")
    print(f"  ├── references.bib")
    print(f"  └── README.md")
    print()
    print("Next: open talk.qmd and edit, or ask Claude to start from `sources/`.")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
