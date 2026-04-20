#!/usr/bin/env python3
"""
make_video.py — Combine slide PNGs + per-slide MP3s into an MP4 with crossfade transitions.

Usage:
    python make_video.py frames/ audio/
    python make_video.py frames/ audio/ --output talk.mp4
    python make_video.py frames/ audio/ --pause 3.0 --fade 0.8
    python make_video.py frames/ audio/ --resolution 1920x1080

Expects:
    frames/slide_001.png, slide_002.png, ...
    audio/slide_001.mp3, slide_002.mp3, ...
"""

from __future__ import annotations
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path


def check_ffmpeg():
    for cmd in ("ffmpeg", "ffprobe"):
        result = subprocess.run(["which", cmd], capture_output=True)
        if result.returncode != 0:
            print(f"Error: {cmd} not found. Install with: brew install ffmpeg")
            sys.exit(1)


def get_duration(path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True
    )
    return float(result.stdout.strip())


def main():
    ap = argparse.ArgumentParser(description="Combine slide PNGs + MP3s into MP4 with crossfade.")
    ap.add_argument("frames", help="Directory containing slide_NNN.png files")
    ap.add_argument("audio", help="Directory containing slide_NNN.mp3 files")
    ap.add_argument("--output", "-o", default=None, help="Output path (default: <frames_parent>/talk.mp4)")
    ap.add_argument("--pause", type=float, default=2.5, help="Seconds of silence between slides (default: 2.5)")
    ap.add_argument("--fade", type=float, default=0.6, help="Crossfade duration in seconds (default: 0.6)")
    ap.add_argument("--resolution", default="1920x1080", help="Output resolution (default: 1920x1080)")
    args = ap.parse_args()

    check_ffmpeg()

    frames_dir = Path(args.frames).expanduser().resolve()
    audio_dir = Path(args.audio).expanduser().resolve()

    if not frames_dir.exists():
        print(f"Error: {frames_dir} not found")
        return 1
    if not audio_dir.exists():
        print(f"Error: {audio_dir} not found")
        return 1

    frames = sorted(frames_dir.glob("slide_*.png"))
    n = len(frames)
    if n == 0:
        print(f"Error: no slide_*.png files found in {frames_dir}")
        return 1

    output = Path(args.output) if args.output else frames_dir.parent / "talk.mp4"
    res_w, res_h = args.resolution.split("x")

    print(f"Slides: {n} | Pause: {args.pause}s | Fade: {args.fade}s | Resolution: {args.resolution}\n")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # Step 1: Pad each audio with silence
        print("[Step 1] Padding audio with silence...")
        padded = []
        for i in range(1, n + 1):
            mp3 = audio_dir / f"slide_{i:03d}.mp3"
            out_mp3 = tmpdir / f"padded_{i:03d}.mp3"

            if mp3.exists():
                dur = get_duration(mp3)
                subprocess.run([
                    "ffmpeg", "-y", "-i", str(mp3),
                    "-af", f"apad=pad_dur={args.pause}",
                    "-c:a", "libmp3lame", "-b:a", "192k",
                    str(out_mp3)
                ], capture_output=True)
                print(f"  [{i:02d}] {dur:.1f}s → {dur + args.pause:.1f}s")
            else:
                subprocess.run([
                    "ffmpeg", "-y",
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                    "-t", "3", "-c:a", "libmp3lame",
                    str(out_mp3)
                ], capture_output=True)
                print(f"  [{i:02d}] (no audio, 3s silence)")

            padded.append(out_mp3)

        # Step 2: Create per-slide video segments
        print("\n[Step 2] Creating video segments...")
        segments = []
        for i in range(n):
            img = frames[i]
            audio = padded[i]
            seg = tmpdir / f"seg_{i:03d}.mp4"
            seg_dur = get_duration(audio)

            subprocess.run([
                "ffmpeg", "-y",
                "-loop", "1", "-i", str(img),
                "-i", str(audio),
                "-c:v", "libx264", "-tune", "stillimage",
                "-c:a", "aac", "-b:a", "192k",
                "-pix_fmt", "yuv420p",
                "-vf", f"scale={res_w}:{res_h}:force_original_aspect_ratio=decrease,pad={res_w}:{res_h}:(ow-iw)/2:(oh-ih)/2:color=black",
                "-t", str(seg_dur),
                str(seg)
            ], capture_output=True)

            segments.append(seg)
            print(f"  [{i+1:02d}/{n}] {seg_dur:.1f}s")

        # Step 3: Concatenate with crossfade
        print(f"\n[Step 3] Concatenating with {args.fade}s crossfade...")

        seg_durations = [get_duration(s) for s in segments]

        if n == 1:
            subprocess.run(["cp", str(segments[0]), str(output)])
        else:
            # Build xfade filter chain
            inputs = []
            for seg in segments:
                inputs.extend(["-i", str(seg)])

            v_filters = []
            a_filters = []
            offset = seg_durations[0] - args.fade

            if n == 2:
                v_filters.append(f"[0:v][1:v]xfade=transition=fade:duration={args.fade}:offset={offset}[vout]")
                a_filters.append(f"[0:a][1:a]acrossfade=d={args.fade}[aout]")
            else:
                v_filters.append(f"[0:v][1:v]xfade=transition=fade:duration={args.fade}:offset={offset}[v01]")
                a_filters.append(f"[0:a][1:a]acrossfade=d={args.fade}[a01]")

                for i in range(2, n):
                    prev_v = "v01" if i == 2 else f"v{i-1}"
                    prev_a = "a01" if i == 2 else f"a{i-1}"
                    offset += seg_durations[i-1] - args.fade
                    out_v = "vout" if i == n - 1 else f"v{i}"
                    out_a = "aout" if i == n - 1 else f"a{i}"

                    v_filters.append(f"[{prev_v}][{i}:v]xfade=transition=fade:duration={args.fade}:offset={offset}[{out_v}]")
                    a_filters.append(f"[{prev_a}][{i}:a]acrossfade=d={args.fade}[{out_a}]")

            filter_complex = ";".join(v_filters + a_filters)
            cmd = [
                "ffmpeg", "-y", *inputs,
                "-filter_complex", filter_complex,
                "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "23",
                "-c:a", "aac", "-b:a", "192k",
                "-pix_fmt", "yuv420p",
                "-movflags", "+faststart",
                str(output)
            ]

            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                print("⚠ xfade failed, falling back to simple concat...")
                concat_file = tmpdir / "concat.txt"
                with open(concat_file, "w") as f:
                    for seg in segments:
                        f.write(f"file '{seg}'\n")
                subprocess.run([
                    "ffmpeg", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(concat_file), "-c", "copy", str(output)
                ], capture_output=True)

    total = get_duration(output)
    mins = int(total // 60)
    secs = int(total % 60)
    size_mb = output.stat().st_size / 1e6
    print(f"\n✓ {output}")
    print(f"  Duration: {mins}:{secs:02d}")
    print(f"  Size: {size_mb:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
