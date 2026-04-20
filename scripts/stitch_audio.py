#!/usr/bin/env python3
"""
stitch_audio.py — Combine per-slide MP3s into a single talk.mp3 and
generate Reveal.js audio-slideshow config.

Usage:
    python stitch_audio.py audio/
    python stitch_audio.py audio/ --silence 2.0
    python stitch_audio.py audio/ --no-stitch

Outputs:
    audio/talk.mp3              continuous narration for rehearsal listening
    audio/audio_config.json     Reveal.js audio-slideshow mapping
    audio/timing_actual.md      per-slide actual durations
"""

from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path


def load_audio(mp3_path: Path):
    try:
        from pydub import AudioSegment
    except ImportError:
        print("Error: pydub not installed. Run: pip install pydub", file=sys.stderr)
        print("Also ensure ffmpeg is installed: brew install ffmpeg", file=sys.stderr)
        sys.exit(1)
    return AudioSegment.from_mp3(str(mp3_path))


def main():
    ap = argparse.ArgumentParser(description="Stitch per-slide MP3s into a single talk.mp3.")
    ap.add_argument("audio_dir", help="Path to audio/ directory containing slide_NNN.mp3 files")
    ap.add_argument("--silence", type=float, default=1.5,
                    help="Seconds of silence between slides (default: 1.5)")
    ap.add_argument("--no-stitch", action="store_true",
                    help="Skip talk.mp3 creation; only generate JSON config")
    ap.add_argument("--timing-predicted", help="Path to timing_report.md for drift comparison")
    args = ap.parse_args()

    audio_dir = Path(args.audio_dir).resolve()
    if not audio_dir.is_dir():
        print(f"Error: {audio_dir} is not a directory.", file=sys.stderr)
        return 1

    mp3_files = sorted(audio_dir.glob("slide_*.mp3"))
    if not mp3_files:
        print(f"Error: no slide_*.mp3 files found in {audio_dir}", file=sys.stderr)
        return 1

    print(f"-> Found {len(mp3_files)} slide MP3s in {audio_dir}")

    from pydub import AudioSegment
    silence = AudioSegment.silent(duration=int(args.silence * 1000))

    slides_info = []
    stitched = AudioSegment.empty() if not args.no_stitch else None

    for mp3 in mp3_files:
        try:
            idx = int(mp3.stem.split("_")[1])
        except (IndexError, ValueError):
            print(f"  skipping {mp3.name} -- unrecognized filename", file=sys.stderr)
            continue
        audio = load_audio(mp3)
        duration_sec = len(audio) / 1000
        slides_info.append({
            "index": idx,
            "audio": f"audio/{mp3.name}",
            "duration": round(duration_sec, 2),
        })
        if not args.no_stitch:
            stitched += audio + silence

    config = {
        "silence_between": args.silence,
        "total_slides": len(slides_info),
        "total_duration": round(sum(s["duration"] for s in slides_info), 2),
        "slides": slides_info,
    }
    config_path = audio_dir / "audio_config.json"
    config_path.write_text(json.dumps(config, indent=2))
    print(f"[OK] Wrote {config_path}")

    if not args.no_stitch:
        talk_mp3 = audio_dir / "talk.mp3"
        print(f"-> Exporting {talk_mp3}...")
        stitched.export(str(talk_mp3), format="mp3", bitrate="128k")
        print(f"[OK] Wrote {talk_mp3} ({len(stitched)/1000:.1f}s)")

    drift_path = audio_dir / "timing_actual.md"
    total_actual = sum(s["duration"] for s in slides_info)
    m_total = int(total_actual // 60)
    s_total = int(total_actual % 60)

    lines = [
        f"# Timing Actual -- {audio_dir.parent.name}",
        "",
        f"- **Total actual duration**: {total_actual:.1f}s ({m_total}:{s_total:02d})",
        f"- **Slides rendered**: {len(slides_info)}",
        f"- **Silence between slides**: {args.silence}s",
        "",
        "## Per-slide actual duration",
        "",
        "| Slide | Duration |",
        "|---|---|",
    ]
    for s in slides_info:
        m = int(s["duration"] // 60)
        sec = int(s["duration"] % 60)
        lines.append(f"| {s['index']:03d} | {m}:{sec:02d} |")

    if args.timing_predicted:
        predicted_path = Path(args.timing_predicted)
        if predicted_path.exists():
            lines.append("")
            lines.append("## Drift vs predicted")
            lines.append("")
            lines.append(f"See also: {predicted_path}")

    drift_path.write_text("\n".join(lines))
    print(f"[OK] Wrote {drift_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
