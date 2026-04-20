#!/usr/bin/env python3
"""
build_pptx.py — Generate a dark-themed PPTX from a talk.qmd file.

Usage:
    python build_pptx.py talk.qmd
    python build_pptx.py talk.qmd --output my-deck.pptx
    python build_pptx.py talk.qmd --font "Noto Sans TC"

Reads slide titles, body content, and speaker notes from ::: {.notes} blocks.
Produces a professional PPTX with dark background, accent bars, and notes pane.
"""

from __future__ import annotations
import argparse
import re
import sys
from pathlib import Path

try:
    from pptx import Presentation
    from pptx.util import Inches, Pt, Emu
    from pptx.enum.text import PP_ALIGN
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
except ImportError:
    print("Error: python-pptx not installed. Run: pip install python-pptx")
    sys.exit(1)

# Import the shared parser
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from parse_qmd import parse_qmd, Slide

# ── Color palette ──
C_DARK   = RGBColor(0x1B, 0x1B, 0x2F)
C_ACCENT = RGBColor(0x00, 0x6B, 0x9F)
C_RED    = RGBColor(0xC0, 0x39, 0x2B)
C_GREEN  = RGBColor(0x27, 0xAE, 0x60)
C_GRAY   = RGBColor(0x7F, 0x8C, 0x8D)
C_LGRAY  = RGBColor(0xEC, 0xF0, 0xF1)
C_WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
C_ORANGE = RGBColor(0xE6, 0x7E, 0x22)
C_BOX    = RGBColor(0x22, 0x2E, 0x3C)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

FONT_NAME = "Microsoft JhengHei"


def add_bg(slide, color=C_DARK):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_shape(slide, left, top, width, height, fill_color):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shp.line.fill.background()
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    return shp


def add_text(slide, left, top, width, height, text, size=18, color=C_WHITE,
             bold=False, align=PP_ALIGN.LEFT, font=FONT_NAME):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.font.name = font
    p.alignment = align
    return txBox


def set_notes(slide, text):
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = text


def parse_body_lines(body: str) -> list[dict]:
    """Parse markdown body into structured lines."""
    lines = []
    for raw_line in body.split("\n"):
        stripped = raw_line.strip()
        if not stripped:
            continue
        if stripped.startswith("## ") or stripped.startswith("# "):
            continue  # skip title (handled separately)
        if stripped.startswith("FIGURE_PLACEHOLDER:"):
            lines.append({"type": "placeholder", "text": stripped})
            continue
        if stripped.startswith("|"):
            lines.append({"type": "table", "text": stripped})
            continue
        if stripped.startswith("- ") or stripped.startswith("* "):
            text = stripped[2:]
            lines.append({"type": "bullet", "text": text})
            continue
        if stripped.startswith("> "):
            lines.append({"type": "quote", "text": stripped[2:]})
            continue
        if stripped.startswith("::: {.column"):
            m = re.search(r'width="(\d+)%"', stripped)
            w = int(m.group(1)) if m else 50
            lines.append({"type": "column_start", "width": w})
            continue
        if stripped == ":::" or stripped.startswith("::: {.columns"):
            continue  # skip div markers
        # Bold line
        if stripped.startswith("**") and stripped.endswith("**"):
            lines.append({"type": "heading", "text": stripped.strip("*").strip()})
            continue
        lines.append({"type": "text", "text": stripped})
    return lines


def detect_slide_type(slide: Slide, index: int, total: int) -> str:
    title_lower = slide.title.lower()
    if index == 1:
        return "title"
    if "thank" in title_lower or "q&a" in title_lower:
        return "thankyou"
    if "reference" in title_lower:
        return "references"
    if "roadmap" in title_lower or "outline" in title_lower or "agenda" in title_lower:
        return "outline"
    if "take-home" in title_lower or "take home" in title_lower or "conclusion" in title_lower:
        return "takehome"
    if "::: {.columns}" in slide.body or "::: {.column" in slide.body:
        return "twocol"
    return "content"


def render_title_slide(prs, slide: Slide, font):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s)
    add_shape(s, Inches(0), Inches(0), SLIDE_W, Inches(0.06), C_ACCENT)

    # Parse body for subtitle
    lines = parse_body_lines(slide.body)
    subtitle = ""
    extra = []
    for ln in lines:
        if ln["type"] == "heading" and not subtitle:
            subtitle = ln["text"]
        elif ln["type"] == "text":
            extra.append(ln["text"])

    add_text(s, Inches(1), Inches(1.8), Inches(11), Inches(1.2),
             slide.title, size=44, color=C_WHITE, bold=True, font=font)
    if subtitle:
        add_text(s, Inches(1), Inches(3.2), Inches(11), Inches(0.8),
                 subtitle, size=24, color=C_ACCENT, font=font)
    for i, line in enumerate(extra):
        add_text(s, Inches(1), Inches(4.2 + i * 0.5), Inches(11), Inches(0.5),
                 line, size=14, color=C_GRAY, font=font)

    if slide.notes:
        set_notes(s, slide.notes)


def render_thankyou_slide(prs, slide: Slide, font):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s)
    add_shape(s, Inches(0), Inches(3.5), SLIDE_W, Inches(0.04), C_ACCENT)
    add_text(s, Inches(0), Inches(2.2), SLIDE_W, Inches(1.0),
             "Thank You", size=54, color=C_WHITE, bold=True, align=PP_ALIGN.CENTER, font=font)
    lines = parse_body_lines(slide.body)
    sub = next((ln["text"] for ln in lines if ln["type"] == "text"), "Questions & Discussion")
    add_text(s, Inches(0), Inches(4.0), SLIDE_W, Inches(0.6),
             sub, size=24, color=C_ACCENT, align=PP_ALIGN.CENTER, font=font)
    if slide.notes:
        set_notes(s, slide.notes)


def render_references_slide(prs, slide: Slide, font):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s)
    add_shape(s, Inches(0), Inches(0), Inches(0.08), SLIDE_H, C_ACCENT)
    add_text(s, Inches(0.8), Inches(0.5), Inches(10), Inches(0.5),
             "References", size=28, color=C_WHITE, bold=True, font=font)
    lines = parse_body_lines(slide.body)
    ref_text = "\n".join(ln["text"] for ln in lines if ln["type"] in ("text", "bullet"))
    if ref_text:
        add_text(s, Inches(0.8), Inches(1.3), Inches(11.5), Inches(5.5),
                 ref_text, size=11, color=C_LGRAY, font=font)
    if slide.notes:
        set_notes(s, slide.notes)


def render_takehome_slide(prs, slide: Slide, n_slides: int, font):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s)
    add_text(s, Inches(0.8), Inches(0.5), Inches(10), Inches(0.5),
             slide.title, size=32, color=C_WHITE, bold=True, font=font)

    lines = parse_body_lines(slide.body)
    bullets = [ln for ln in lines if ln["type"] in ("bullet", "text", "heading", "quote")]
    for i, ln in enumerate(bullets):
        y = Inches(1.5 + i * 1.5)
        clr = [C_ACCENT, C_GREEN, C_ORANGE][i % 3]
        add_shape(s, Inches(0.8), y, Inches(0.08), Inches(1.2), clr)
        add_text(s, Inches(1.3), y, Inches(0.5), Inches(1.2),
                 str(i + 1), size=32, color=clr, bold=True, font=font)
        add_text(s, Inches(2.2), y + Inches(0.1), Inches(10), Inches(1.1),
                 ln["text"], size=18, color=C_WHITE, font=font)

    add_text(s, Inches(12.3), Inches(7.0), Inches(1), Inches(0.4),
             f"{n_slides}", size=10, color=C_GRAY, align=PP_ALIGN.RIGHT, font=font)
    if slide.notes:
        set_notes(s, slide.notes)


def render_content_slide(prs, slide: Slide, slide_idx: int, n_slides: int, font):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s)
    # Accent bar
    add_shape(s, Inches(0), Inches(0), Inches(0.08), SLIDE_H, C_ACCENT)

    # Title
    add_text(s, Inches(0.8), Inches(0.5), Inches(11), Inches(0.6),
             slide.title, size=28, color=C_WHITE, bold=True, font=font)

    # Body content
    lines = parse_body_lines(slide.body)
    y = Inches(1.5)

    # Check for tables
    table_lines = [ln for ln in lines if ln["type"] == "table"]
    non_table_lines = [ln for ln in lines if ln["type"] != "table"]

    # Render non-table content
    for ln in non_table_lines:
        if y > Inches(6.5):
            break

        if ln["type"] == "heading":
            add_text(s, Inches(0.8), y, Inches(11), Inches(0.5),
                     ln["text"], size=18, color=C_ACCENT, bold=True, font=font)
            y += Inches(0.55)

        elif ln["type"] == "bullet":
            text = ln["text"]
            # Handle **bold** within text
            is_bold = text.startswith("**") and "**" in text[2:]
            display = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
            add_text(s, Inches(1.2), y, Inches(10.5), Inches(0.45),
                     f"•  {display}", size=15, color=C_LGRAY, bold=is_bold, font=font)
            y += Inches(0.5)

        elif ln["type"] == "quote":
            add_shape(s, Inches(0.8), y, Inches(0.06), Inches(0.6), C_ACCENT)
            add_text(s, Inches(1.2), y, Inches(10.5), Inches(0.6),
                     ln["text"], size=15, color=C_ACCENT, font=font)
            y += Inches(0.7)

        elif ln["type"] == "text":
            display = re.sub(r"\*\*(.+?)\*\*", r"\1", ln["text"])
            is_bold = "**" in ln["text"]
            clr = C_ORANGE if is_bold else C_LGRAY
            add_text(s, Inches(0.8), y, Inches(11), Inches(0.45),
                     display, size=15, color=clr, bold=is_bold, font=font)
            y += Inches(0.5)

        elif ln["type"] == "placeholder":
            desc = ln["text"].replace("FIGURE_PLACEHOLDER:", "").strip()
            box = add_shape(s, Inches(2), y, Inches(9), Inches(2), C_BOX)
            add_text(s, Inches(2.5), y + Inches(0.7), Inches(8), Inches(0.5),
                     f"[ {desc} ]", size=14, color=C_GRAY, align=PP_ALIGN.CENTER, font=font)
            y += Inches(2.2)

    # Render table if present
    if table_lines:
        # Parse markdown table
        rows_raw = [ln["text"] for ln in table_lines]
        rows = []
        for row in rows_raw:
            cells = [c.strip() for c in row.strip("|").split("|")]
            if all(set(c) <= set("- :") for c in cells):
                continue  # separator row
            rows.append(cells)

        if rows:
            n_cols = max(len(r) for r in rows)
            col_w = min(Inches(11) / n_cols, Inches(3.5))
            for i, row in enumerate(rows):
                for j, cell in enumerate(row):
                    if j >= n_cols:
                        break
                    is_header = (i == 0)
                    cell_display = re.sub(r"\*\*(.+?)\*\*", r"\1", cell)
                    is_bold_cell = "**" in cell
                    add_text(s, Inches(0.8) + j * col_w, y, col_w, Inches(0.4),
                             cell_display, size=12,
                             color=C_ACCENT if is_header else (C_GREEN if is_bold_cell else C_LGRAY),
                             bold=is_header or is_bold_cell, font=font)
                y += Inches(0.4)

    # Slide number
    add_text(s, Inches(12.3), Inches(7.0), Inches(1), Inches(0.4),
             f"{slide_idx}/{n_slides}", size=10, color=C_GRAY, align=PP_ALIGN.RIGHT, font=font)

    if slide.notes:
        set_notes(s, slide.notes)


def render_twocol_slide(prs, slide: Slide, slide_idx: int, n_slides: int, font):
    """Render a two-column slide."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s)
    add_shape(s, Inches(0), Inches(0), Inches(0.08), SLIDE_H, C_ACCENT)

    add_text(s, Inches(0.8), Inches(0.5), Inches(11), Inches(0.6),
             slide.title, size=28, color=C_WHITE, bold=True, font=font)

    # Split body into columns
    body = slide.body
    col_pattern = r"::: \{\.column[^}]*\}(.*?):::"
    cols = re.findall(col_pattern, body, re.DOTALL)

    # Also get text outside columns
    outside = re.sub(r"::: \{\.columns\}.*?:::\s*:::", "", body, flags=re.DOTALL).strip()
    outside_lines = [l.strip() for l in outside.split("\n") if l.strip() and not l.strip().startswith(":::")]

    if len(cols) >= 2:
        for col_idx, col_content in enumerate(cols[:2]):
            x_start = Inches(0.8) if col_idx == 0 else Inches(7.0)
            width = Inches(5.5)
            y = Inches(1.5)

            col_lines = col_content.strip().split("\n")
            for line in col_lines:
                line = line.strip()
                if not line:
                    continue
                if line.startswith("**") and line.endswith("**"):
                    add_text(s, x_start, y, width, Inches(0.5),
                             line.strip("*").strip(), size=18, color=C_ACCENT, bold=True, font=font)
                    y += Inches(0.55)
                elif line.startswith("- ") or line.startswith("* "):
                    add_text(s, x_start + Inches(0.3), y, width - Inches(0.3), Inches(0.4),
                             f"•  {line[2:]}", size=14, color=C_LGRAY, font=font)
                    y += Inches(0.45)
                else:
                    add_text(s, x_start, y, width, Inches(0.4),
                             line, size=14, color=C_LGRAY, font=font)
                    y += Inches(0.45)
    else:
        # Fallback to single column
        render_content_slide.__wrapped__(prs, slide, slide_idx, n_slides, font)
        return

    # Render outside-column text at bottom
    y = Inches(5.5)
    for line in outside_lines:
        if not line or line.startswith("## ") or line.startswith("# "):
            continue
        display = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
        is_bold = "**" in line
        add_text(s, Inches(0.8), y, Inches(11.5), Inches(0.5),
                 display, size=15, color=C_ORANGE if is_bold else C_LGRAY, bold=is_bold, font=font)
        y += Inches(0.5)

    add_text(s, Inches(12.3), Inches(7.0), Inches(1), Inches(0.4),
             f"{slide_idx}/{n_slides}", size=10, color=C_GRAY, align=PP_ALIGN.RIGHT, font=font)

    if slide.notes:
        set_notes(s, slide.notes)


def build(qmd_path: Path, output: Path | None = None, font: str = FONT_NAME):
    _, slides = parse_qmd(qmd_path)
    n = len(slides)

    if not slides:
        print("No slides found in the .qmd file.")
        return

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    for slide in slides:
        stype = detect_slide_type(slide, slide.index, n)

        if stype == "title":
            render_title_slide(prs, slide, font)
        elif stype == "thankyou":
            render_thankyou_slide(prs, slide, font)
        elif stype == "references":
            render_references_slide(prs, slide, font)
        elif stype == "takehome":
            render_takehome_slide(prs, slide, n, font)
        elif stype == "twocol":
            render_twocol_slide(prs, slide, slide.index, n, font)
        else:
            render_content_slide(prs, slide, slide.index, n, font)

    out = output or (qmd_path.parent / "talk.pptx")
    prs.save(str(out))
    print(f"✓ Saved {out} — {n} slides")


def main():
    ap = argparse.ArgumentParser(description="Generate dark-themed PPTX from talk.qmd")
    ap.add_argument("qmd", help="Path to talk.qmd")
    ap.add_argument("--output", "-o", help="Output PPTX path (default: talk_dir/talk.pptx)")
    ap.add_argument("--font", default=FONT_NAME, help=f"Font name (default: {FONT_NAME})")
    args = ap.parse_args()

    qmd_path = Path(args.qmd).expanduser().resolve()
    if not qmd_path.exists():
        print(f"Error: {qmd_path} not found")
        return 1

    output = Path(args.output).expanduser().resolve() if args.output else None
    build(qmd_path, output, args.font)
    return 0


if __name__ == "__main__":
    sys.exit(main())
