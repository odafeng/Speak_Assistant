"""
text_cleaner.py — Clean speaker notes for TTS.

Applies cleaning rules in a fixed order (see references/voice-narration.md
section "Text cleaning for TTS").

Can be run standalone to preview cleaned output:
    python text_cleaner.py talk.qmd --preview
"""

from __future__ import annotations
import re
from pathlib import Path


# Ordered list of (regex_pattern, replacement) rules.
# Applied sequentially; later rules see the output of earlier ones.
CLEANING_RULES = [
    # 1. Strip FIGURE_PLACEHOLDER lines entirely
    (re.compile(r"FIGURE_PLACEHOLDER:[^\n]*\n?"), ""),

    # 2. Strip code fences ``` ... ```
    (re.compile(r"```[\s\S]*?```"), ""),

    # 3. Strip inline code `...` (keep content without backticks)
    (re.compile(r"`([^`\n]+)`"), r"\1"),

    # 4. Strip URLs (http(s)://...)
    (re.compile(r"https?://\S+"), ""),

    # 5. Strip markdown images ![alt](url)
    (re.compile(r"!\[[^\]]*\]\([^)]*\)"), ""),

    # 6. Strip markdown links [text](url) — keep just text
    (re.compile(r"\[([^\]]+)\]\([^)]+\)"), r"\1"),

    # 7. Strip bold/italic markers (**, __, *, _) — keep content
    (re.compile(r"\*\*([^*\n]+)\*\*"), r"\1"),
    (re.compile(r"__([^_\n]+)__"), r"\1"),
    (re.compile(r"(?<![*\w])\*([^*\n]+)\*(?![*\w])"), r"\1"),
    (re.compile(r"(?<![_\w])_([^_\n]+)_(?![_\w])"), r"\1"),

    # 8. Strip blockquote markers (> at line start) — keep content
    (re.compile(r"^\s*> ?", re.MULTILINE), ""),

    # 9. Strip Quarto fenced div markers ::: {...} and :::
    (re.compile(r":::\s*\{[^}]*\}\s*"), ""),
    (re.compile(r":::\s*"), ""),

    # 10. Strip all-caps parenthetical asides like (TODO: ...) or (XXX ...)
    (re.compile(r"\([A-Z]{2,}[^)]*\)"), ""),

    # 11. Collapse consecutive newlines
    (re.compile(r"\n{2,}"), "\n"),

    # 12. Collapse multiple spaces
    (re.compile(r"[ \t]+"), " "),

    # 13. Trim leading/trailing whitespace per line
    (re.compile(r"^[ \t]+|[ \t]+$", re.MULTILINE), ""),
]


# Simple LaTeX → spoken form for common patterns. Complex math is stripped.
LATEX_SPOKEN = [
    # $p < 0.001$ style
    (re.compile(r"\$p\s*<\s*0\.001\$"), "p less than zero point zero zero one"),
    (re.compile(r"\$p\s*<\s*0\.01\$"), "p less than zero point zero one"),
    (re.compile(r"\$p\s*<\s*0\.05\$"), "p less than zero point zero five"),
    (re.compile(r"\$p\s*=\s*([\d.]+)\$"), lambda m: f"p equals {_number_to_words(m.group(1))}"),
    # Display math $$ ... $$
    (re.compile(r"\$\$[\s\S]*?\$\$"), ""),
    # Inline math $...$ — strip anything remaining after specific rules above
    (re.compile(r"\$[^$]*\$"), ""),
]


def _number_to_words(num_str: str) -> str:
    """Convert '0.001' to 'zero point zero zero one'. Simple cases only."""
    digit_names = {
        "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four",
        "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine",
    }
    if "." in num_str:
        integer, decimal = num_str.split(".")
        integer_part = " ".join(digit_names.get(c, c) for c in integer) if integer else "zero"
        decimal_part = " ".join(digit_names.get(c, c) for c in decimal)
        return f"{integer_part} point {decimal_part}"
    return " ".join(digit_names.get(c, c) for c in num_str)


def clean_citations(text: str, bib_lookup: dict | None = None) -> str:
    """Convert @citekey to readable form or strip.

    If bib_lookup provided: @huang2025sdi → '(Huang et al., 2025)'
    Else: strip citations entirely.
    """
    def replace_cite(match):
        key = match.group(1)
        if bib_lookup and key in bib_lookup:
            entry = bib_lookup[key]
            return f"({entry.get('first_author_last', 'Author')} et al., {entry.get('year', '')})"
        return ""

    # Match @citekey patterns, being careful not to match emails
    # Quarto citation: @word or [@word; @word] or [-@word]
    text = re.sub(r"\[(?:[^]]*?@[\w:-]+[^]]*?)\]", lambda m: _resolve_bracketed_cites(m.group(0), bib_lookup), text)
    text = re.sub(r"(?<![\w@])@([\w:-]+)", replace_cite, text)
    return text


def _resolve_bracketed_cites(bracket_content: str, bib_lookup: dict | None) -> str:
    """Handle [@key1; @key2] or [-@key1, p. 5] style bracket citations."""
    if bib_lookup is None:
        return ""
    keys = re.findall(r"@([\w:-]+)", bracket_content)
    if not keys:
        return ""
    resolved = []
    for k in keys:
        if k in bib_lookup:
            entry = bib_lookup[k]
            resolved.append(f"{entry.get('first_author_last', 'Author')} et al., {entry.get('year', '')}")
    if not resolved:
        return ""
    return "(" + "; ".join(resolved) + ")"


def clean_text(text: str, bib_lookup: dict | None = None) -> str:
    """Apply all cleaning rules in order. Return TTS-ready text."""
    # Step 1: citations (before markdown rules so citekeys aren't mangled)
    text = clean_citations(text, bib_lookup)
    # Step 2: LaTeX math to spoken form
    for pattern, replacement in LATEX_SPOKEN:
        if callable(replacement):
            text = pattern.sub(replacement, text)
        else:
            text = pattern.sub(replacement, text)
    # Step 3: all other cleaning rules
    for pattern, replacement in CLEANING_RULES:
        text = pattern.sub(replacement, text)
    # Final whitespace tidy
    text = text.strip()
    return text


def load_bib_lookup(bib_path: Path) -> dict:
    """Parse a BibTeX file into a simple lookup: {citekey: {first_author_last, year}}.

    Minimal parser — handles well-formed entries only. For complex BibTeX, use bibtexparser.
    """
    if not bib_path.exists():
        return {}
    content = bib_path.read_text(encoding="utf-8")
    entries = {}
    # Match @article{key, ... } and similar top-level entries
    entry_pattern = re.compile(
        r"@\w+\{\s*([\w:-]+)\s*,\s*([^@]*?)\n\}",
        re.DOTALL,
    )
    for match in entry_pattern.finditer(content):
        key = match.group(1)
        fields_blob = match.group(2)
        # Extract author and year fields (simple key=value parsing)
        author_match = re.search(r"author\s*=\s*[{\"]([^}\"]+)[}\"]", fields_blob, re.IGNORECASE)
        year_match = re.search(r"year\s*=\s*\{?\s*(\d{4})\s*\}?", fields_blob, re.IGNORECASE)
        first_author_last = ""
        if author_match:
            authors_raw = author_match.group(1)
            first = authors_raw.split(" and ")[0].strip()
            # Handle "Last, First" or "First Last"
            if "," in first:
                first_author_last = first.split(",")[0].strip()
            else:
                first_author_last = first.split()[-1].strip()
        entries[key] = {
            "first_author_last": first_author_last,
            "year": year_match.group(1) if year_match else "",
        }
    return entries


if __name__ == "__main__":
    import argparse
    from parse_qmd import parse_qmd

    ap = argparse.ArgumentParser(description="Preview TTS-cleaned speaker notes.")
    ap.add_argument("qmd", help="Path to talk.qmd")
    ap.add_argument("--bib", help="Path to references.bib (optional)")
    ap.add_argument("--preview", action="store_true", help="Print cleaned notes")
    args = ap.parse_args()

    qmd_path = Path(args.qmd)
    bib_path = Path(args.bib) if args.bib else qmd_path.parent / "references.bib"
    bib_lookup = load_bib_lookup(bib_path)

    _, slides = parse_qmd(qmd_path)
    for s in slides:
        cleaned = clean_text(s.notes, bib_lookup)
        print(f"\n===== Slide {s.index:02d}: {s.title} =====")
        print(cleaned if cleaned else "(no speaker notes)")
        print(f"[chars for TTS: {len(cleaned)}]")
