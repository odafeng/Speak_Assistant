#!/usr/bin/env python3
"""
check_timing.py — Validate speaker notes word count vs time budget.

Usage:
    python check_timing.py talk.qmd --duration 30
    python check_timing.py talk.qmd --duration 30 --wpm 140 --cpm 180

Reads ~/.config/make-slides/pace.env for calibrated values if available.

Outputs:
    - Per-slide budget vs actual comparison
    - Slides flagged as >15% off budget
    - Total duration estimate
    - Writes timing_report.md next to talk.qmd
"""

from __future__ import annotations
import argparse
import os
import re
from pathlib import Path

from parse_qmd import parse_qmd


CONFIG_DIR = Path.home() / ".config" / "make-slides"
PACE_CONFIG = CONFIG_DIR / "pace.env"

# Defaults
DEFAULT_ENGLISH_WPM = 140
DEFAULT_MANDARIN_CPM = 180

# Per-slide-type multipliers (speaking slows down for complex content)
# Applied to the configured wpm/cpm to get an effective rate
COMPLEXITY_MULTIPLIERS = {
    "has_figure": 0.85,   # slide has FIGURE_PLACEHOLDER
    "has_math": 0.85,     # slide has $...$ or $$...$$
    "has_table": 0.9,     # slide has markdown table
}


def load_pace_config() -> dict:
    """Read pace.env if present; else return defaults."""
    config = {"english_wpm": DEFAULT_ENGLISH_WPM, "mandarin_cpm": DEFAULT_MANDARIN_CPM}
    if PACE_CONFIG.exists():
        for line in PACE_CONFIG.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, val = line.split("=", 1)
                key = key.strip().lower()
                val = val.strip()
                if key == "english_wpm":
                    config["english_wpm"] = int(val)
                elif key == "mandarin_cpm":
                    config["mandarin_cpm"] = int(val)
    return config


def complexity_multiplier(slide_body: str, slide_notes: str) -> tuple[float, list[str]]:
    """Return (multiplier, reasons) for this slide's complexity."""
    multiplier = 1.0
    reasons = []
    combined = slide_body + "\n" + slide_notes
    if "FIGURE_PLACEHOLDER" in combined or re.search(r"!\[.*?\]\(", combined):
        multiplier *= COMPLEXITY_MULTIPLIERS["has_figure"]
        reasons.append("figure")
    if re.search(r"\$[^$\n]+\$|\$\$[\s\S]*?\$\$", combined):
        multiplier *= COMPLEXITY_MULTIPLIERS["has_math"]
        reasons.append("math")
    # Markdown table detection (pipes + separator row)
    if re.search(r"\n\s*\|.*\|\s*\n\s*\|[\s:|-]+\|", combined):
        multiplier *= COMPLEXITY_MULTIPLIERS["has_table"]
        reasons.append("table")
    return multiplier, reasons


def estimate_slide_seconds(slide, english_wpm: int, mandarin_cpm: int) -> tuple[float, float, list[str]]:
    """Return (seconds, multiplier, reasons)."""
    breakdown = slide.language_breakdown()
    en_words = breakdown["english_words"]
    cjk_chars = breakdown["cjk_chars"]
    multiplier, reasons = complexity_multiplier(slide.body, slide.notes)
    # Base seconds (no multiplier)
    en_seconds = (en_words / english_wpm) * 60 if english_wpm > 0 else 0
    cjk_seconds = (cjk_chars / mandarin_cpm) * 60 if mandarin_cpm > 0 else 0
    base_seconds = en_seconds + cjk_seconds
    # Slower rate = more time; multiplier <1 means base / multiplier
    adjusted_seconds = base_seconds / multiplier if multiplier > 0 else base_seconds
    return adjusted_seconds, multiplier, reasons


def format_seconds(s: float) -> str:
    m = int(s // 60)
    sec = int(s % 60)
    return f"{m}:{sec:02d}"


def main():
    ap = argparse.ArgumentParser(description="Validate speaker notes timing.")
    ap.add_argument("qmd", help="Path to talk.qmd")
    ap.add_argument("--duration", type=float, required=True,
                    help="Target total duration in minutes (excluding Q&A)")
    ap.add_argument("--wpm", type=int, help="Override English wpm")
    ap.add_argument("--cpm", type=int, help="Override Mandarin chars per minute")
    ap.add_argument("--tolerance", type=float, default=0.15,
                    help="Fraction tolerance for flagging (default 0.15 = ±15%%)")
    ap.add_argument("--json", action="store_true", help="Output JSON instead of markdown")
    args = ap.parse_args()

    qmd_path = Path(args.qmd).resolve()
    if not qmd_path.exists():
        print(f"Error: {qmd_path} not found")
        return 1

    config = load_pace_config()
    english_wpm = args.wpm or config["english_wpm"]
    mandarin_cpm = args.cpm or config["mandarin_cpm"]

    _, slides = parse_qmd(qmd_path)
    if not slides:
        print("Error: no slides parsed from .qmd")
        return 1

    target_seconds = args.duration * 60

    # Per-slide estimation
    slide_estimates = []
    total_seconds = 0.0
    for s in slides:
        secs, mult, reasons = estimate_slide_seconds(s, english_wpm, mandarin_cpm)
        slide_estimates.append({
            "slide": s,
            "seconds": secs,
            "multiplier": mult,
            "reasons": reasons,
        })
        total_seconds += secs

    # Per-slide budget (proportional allocation)
    # Budget for each slide is: (total_target / num_slides_with_notes) — but only for slides with notes
    slides_with_notes = [e for e in slide_estimates if e["slide"].notes.strip()]
    if not slides_with_notes:
        print("Warning: no slides have speaker notes yet")
        return 0
    budget_per_slide = target_seconds / len(slides_with_notes)

    # Flag slides
    flagged = []
    for est in slide_estimates:
        if not est["slide"].notes.strip():
            est["flag"] = "no-notes"
            continue
        drift_frac = (est["seconds"] - budget_per_slide) / budget_per_slide
        est["drift_frac"] = drift_frac
        est["budget"] = budget_per_slide
        if abs(drift_frac) > args.tolerance:
            est["flag"] = "over" if drift_frac > 0 else "under"
            flagged.append(est)
        else:
            est["flag"] = "ok"

    # Total drift
    total_drift = total_seconds - target_seconds
    total_drift_frac = total_drift / target_seconds if target_seconds > 0 else 0

    # Write report
    report_path = qmd_path.parent / "timing_report.md"
    lines = []
    lines.append(f"# Timing Report — {qmd_path.name}\n")
    lines.append(f"- **Target duration**: {args.duration:.1f} min ({format_seconds(target_seconds)})")
    lines.append(f"- **Estimated total**: {format_seconds(total_seconds)}")
    lines.append(f"- **Drift**: {'+' if total_drift >= 0 else ''}{total_drift:.0f}s ({total_drift_frac*100:+.1f}%)")
    lines.append(f"- **English wpm**: {english_wpm}  |  **Mandarin cpm**: {mandarin_cpm}")
    lines.append(f"- **Slides**: {len(slides)} total, {len(slides_with_notes)} with notes")
    lines.append("")
    lines.append("## Per-slide breakdown\n")
    lines.append("| # | Title | Words | Mult | Est | Budget | Drift | Flag |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for est in slide_estimates:
        s = est["slide"]
        wc = s.notes_word_count()
        if est.get("flag") == "no-notes":
            lines.append(f"| {s.index:02d} | {s.title[:40]} | 0 | — | — | — | — | no-notes |")
            continue
        reasons = ",".join(est["reasons"]) if est["reasons"] else "—"
        drift_str = f"{est['drift_frac']*100:+.0f}%"
        flag_icon = {"ok": "✓", "over": "⚠ over", "under": "⚠ under"}[est["flag"]]
        lines.append(
            f"| {s.index:02d} | {s.title[:40]} | {wc} | {est['multiplier']:.2f} ({reasons}) | "
            f"{format_seconds(est['seconds'])} | {format_seconds(est['budget'])} | {drift_str} | {flag_icon} |"
        )
    lines.append("")
    if flagged:
        lines.append("## Flagged slides\n")
        for est in flagged:
            s = est["slide"]
            direction = "trim the notes or split the slide" if est["flag"] == "over" else "expand the notes or merge with adjacent slide"
            lines.append(f"- **Slide {s.index:02d} ({s.title})**: {est['drift_frac']*100:+.0f}% — {direction}")
    else:
        lines.append("## No slides flagged. ✓\n")

    report_path.write_text("\n".join(lines), encoding="utf-8")

    # Console output
    if args.json:
        import json
        print(json.dumps({
            "target_seconds": target_seconds,
            "estimated_seconds": total_seconds,
            "drift_seconds": total_drift,
            "drift_frac": total_drift_frac,
            "flagged_slide_indices": [e["slide"].index for e in flagged],
        }, indent=2))
    else:
        print(f"\nTarget: {format_seconds(target_seconds)}  |  Est: {format_seconds(total_seconds)}  |  Drift: {total_drift:+.0f}s ({total_drift_frac*100:+.1f}%)")
        if flagged:
            print(f"\n⚠ {len(flagged)} slide(s) flagged (>±{args.tolerance*100:.0f}%):")
            for est in flagged:
                s = est["slide"]
                print(f"  [{s.index:02d}] {s.title[:50]} — {est['drift_frac']*100:+.0f}%")
        else:
            print("✓ All slides within tolerance.")
        print(f"\nFull report: {report_path}")

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
