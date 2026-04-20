"""
parse_qmd.py — Parse a Quarto .qmd presentation into slides with speaker notes.

Slides are delimited by `---` on its own line, or by `##` headers.
Speaker notes live in `::: {.notes}` ... `:::` blocks.

Used by: check_timing.py, narrate.py
"""

from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import re


@dataclass
class Slide:
    index: int  # 1-based
    title: str
    body: str  # slide content without notes
    notes: str  # speaker notes (the `::: {.notes}` block content)
    raw: str  # full slide source

    def notes_word_count(self) -> int:
        """Language-aware word count. Counts English words AND CJK characters separately."""
        if not self.notes:
            return 0
        # Strip figure placeholders from word count (they won't be narrated)
        text = re.sub(r"FIGURE_PLACEHOLDER:[^\n]*", "", self.notes)
        # Strip latex
        text = re.sub(r"\$\$.*?\$\$", "", text, flags=re.DOTALL)
        text = re.sub(r"\$[^$]*\$", "", text)
        # CJK characters (each char ~= one "word" in Chinese)
        cjk_chars = re.findall(r"[\u4e00-\u9fff\u3400-\u4dbf]", text)
        # Remove CJK for English word counting
        text_no_cjk = re.sub(r"[\u4e00-\u9fff\u3400-\u4dbf]", " ", text)
        english_words = re.findall(r"[A-Za-z][A-Za-z0-9'-]*", text_no_cjk)
        return len(english_words) + len(cjk_chars)

    def language_breakdown(self) -> dict:
        """Return dict with 'english_words' and 'cjk_chars' counts."""
        if not self.notes:
            return {"english_words": 0, "cjk_chars": 0}
        text = re.sub(r"FIGURE_PLACEHOLDER:[^\n]*", "", self.notes)
        text = re.sub(r"\$\$.*?\$\$", "", text, flags=re.DOTALL)
        text = re.sub(r"\$[^$]*\$", "", text)
        cjk_chars = len(re.findall(r"[\u4e00-\u9fff\u3400-\u4dbf]", text))
        text_no_cjk = re.sub(r"[\u4e00-\u9fff\u3400-\u4dbf]", " ", text)
        english_words = len(re.findall(r"[A-Za-z][A-Za-z0-9'-]*", text_no_cjk))
        return {"english_words": english_words, "cjk_chars": cjk_chars}


def _strip_yaml_frontmatter(content: str) -> tuple[str, str]:
    """Return (frontmatter, body)."""
    if not content.startswith("---\n"):
        return "", content
    try:
        end_idx = content.index("\n---\n", 4)
    except ValueError:
        return "", content
    frontmatter = content[4:end_idx]
    body = content[end_idx + 5:]
    return frontmatter, body


def _split_slides(body: str) -> list[str]:
    """Split the .qmd body into slide-sized chunks.

    Heuristic: slides are separated by `---` on its own line (Quarto's default
    slide delimiter) OR by an `##` level-2 header (if no `---` separators exist).
    """
    # First try --- separator
    parts = re.split(r"\n---\n", body)
    if len(parts) > 1:
        return [p.strip() for p in parts if p.strip()]

    # Fall back to ## header splitting
    parts = re.split(r"\n(?=## )", body)
    return [p.strip() for p in parts if p.strip()]


def _extract_notes(slide_raw: str) -> tuple[str, str]:
    """Extract `::: {.notes}` block. Return (body_without_notes, notes_content)."""
    # Quarto's fenced div syntax: ::: {.notes} ... :::
    pattern = r"::: \{\.notes\}\n(.*?)\n:::"
    match = re.search(pattern, slide_raw, flags=re.DOTALL)
    if not match:
        return slide_raw, ""
    notes = match.group(1).strip()
    body = slide_raw[:match.start()] + slide_raw[match.end():]
    return body.strip(), notes


def _extract_title(slide_raw: str) -> str:
    """Get the slide title — first line starting with `# ` or `## `."""
    lines = slide_raw.split("\n")
    for line in lines:
        line = line.strip()
        if line.startswith("## "):
            # Strip Quarto attribute blocks like {.smaller}
            title = re.sub(r"\s*\{[^}]*\}\s*$", "", line[3:])
            return title.strip()
        if line.startswith("# "):
            title = re.sub(r"\s*\{[^}]*\}\s*$", "", line[2:])
            return title.strip()
    return "(untitled)"


def parse_qmd(qmd_path: Path) -> tuple[str, list[Slide]]:
    """Parse a .qmd file. Return (yaml_frontmatter, list_of_slides)."""
    content = qmd_path.read_text(encoding="utf-8")
    frontmatter, body = _strip_yaml_frontmatter(content)
    slide_chunks = _split_slides(body)
    slides = []
    for i, chunk in enumerate(slide_chunks, start=1):
        body_no_notes, notes = _extract_notes(chunk)
        title = _extract_title(body_no_notes)
        slides.append(Slide(
            index=i,
            title=title,
            body=body_no_notes,
            notes=notes,
            raw=chunk,
        ))
    return frontmatter, slides


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("Usage: python parse_qmd.py <talk.qmd>")
        sys.exit(1)
    path = Path(sys.argv[1])
    if not path.exists():
        print(f"File not found: {path}")
        sys.exit(1)
    _, slides = parse_qmd(path)
    print(f"Parsed {len(slides)} slides:\n")
    for s in slides:
        wc = s.notes_word_count()
        breakdown = s.language_breakdown()
        print(f"  [{s.index:02d}] {s.title}")
        print(f"       notes: {wc} units ({breakdown['english_words']} EN words + {breakdown['cjk_chars']} CJK chars)")
