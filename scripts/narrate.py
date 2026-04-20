#!/usr/bin/env python3
"""
narrate.py — Generate per-slide MP3 narration from speaker notes using ElevenLabs.

Usage:
    python narrate.py talk.qmd
    python narrate.py talk.qmd --dry-run          # Show char count, no API calls
    python narrate.py talk.qmd --force            # Regenerate all slides (ignore cache)
    python narrate.py talk.qmd --only 05,11,14    # Only narrate specific slides
    python narrate.py talk.qmd --stability 0.35 --style 0.2   # Override voice settings

Outputs:
    <talk_dir>/audio/slide_NNN.mp3
    <talk_dir>/audio/.cache.json      (content hashes for skip-if-unchanged logic)
    <talk_dir>/audio/char_counts.json (for billing transparency)
"""

from __future__ import annotations
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

from parse_qmd import parse_qmd
from text_cleaner import clean_text, load_bib_lookup


CONFIG_DIR = Path.home() / ".config" / "make-slides"
API_KEY_FILE = CONFIG_DIR / ".env"
VOICE_FILE = CONFIG_DIR / "voice.env"

DEFAULT_MODEL = "eleven_multilingual_v2"
DEFAULT_OUTPUT_FORMAT = "mp3_44100_128"

DEFAULT_VOICE_SETTINGS = {
    "stability": 0.5,
    "similarity_boost": 0.75,
    "style": 0.0,
    "use_speaker_boost": True,
}


def load_env_file(path: Path) -> dict:
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def get_api_key() -> str:
    env = load_env_file(API_KEY_FILE)
    key = env.get("ELEVENLABS_API_KEY") or os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError(
            f"ELEVENLABS_API_KEY not found. Create {API_KEY_FILE}:\n"
            f"  echo 'ELEVENLABS_API_KEY=sk_xxx...' > {API_KEY_FILE}"
        )
    return key


def get_voice_config() -> dict:
    cfg = load_env_file(VOICE_FILE)
    if not cfg.get("VOICE_ID"):
        raise RuntimeError(
            f"No voice configured. Run:\n"
            f"  python clone_voice.py --sample path/to/sample.mp3 --name my-voice"
        )
    return cfg


def content_hash(text: str, settings: dict, model: str) -> str:
    """Hash the cleaned text + settings — used to skip regeneration of unchanged slides."""
    blob = json.dumps({
        "text": text,
        "settings": settings,
        "model": model,
    }, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def load_cache(cache_path: Path) -> dict:
    if cache_path.exists():
        try:
            return json.loads(cache_path.read_text())
        except Exception:
            return {}
    return {}


def save_cache(cache_path: Path, cache: dict) -> None:
    cache_path.write_text(json.dumps(cache, indent=2))


def parse_only_spec(spec: str) -> set[int]:
    """Parse '05,11-14,18' into {5, 11, 12, 13, 14, 18}."""
    out = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out.update(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return out


def generate_audio(client, text: str, voice_id: str, model: str,
                   settings: dict, output_format: str, output_path: Path) -> None:
    """Call ElevenLabs TTS and write MP3 to output_path."""
    # Modern SDK: client.text_to_speech.convert returns bytes or an iterator
    response = client.text_to_speech.convert(
        voice_id=voice_id,
        text=text,
        model_id=model,
        output_format=output_format,
        voice_settings=settings,
    )
    with open(output_path, "wb") as f:
        if hasattr(response, "__iter__") and not isinstance(response, (bytes, bytearray)):
            for chunk in response:
                f.write(chunk)
        else:
            f.write(response)


def main():
    ap = argparse.ArgumentParser(description="Generate per-slide narration via ElevenLabs TTS.")
    ap.add_argument("qmd", help="Path to talk.qmd")
    ap.add_argument("--dry-run", action="store_true", help="Show char count; no API calls")
    ap.add_argument("--force", action="store_true", help="Regenerate all slides, ignoring cache")
    ap.add_argument("--only", help="Comma-separated slide indices, e.g. '05,11,14' or '10-15'")
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"Model ID (default: {DEFAULT_MODEL})")
    ap.add_argument("--stability", type=float, help="Override stability (0-1)")
    ap.add_argument("--similarity-boost", type=float, help="Override similarity_boost (0-1)")
    ap.add_argument("--style", type=float, help="Override style (0-1)")
    ap.add_argument("--output-format", default=DEFAULT_OUTPUT_FORMAT,
                    help=f"Output format (default: {DEFAULT_OUTPUT_FORMAT})")
    ap.add_argument("--bib", help="Path to references.bib (default: talk_dir/references.bib)")
    args = ap.parse_args()

    qmd_path = Path(args.qmd).resolve()
    if not qmd_path.exists():
        print(f"Error: {qmd_path} not found", file=sys.stderr)
        return 1

    talk_dir = qmd_path.parent
    audio_dir = talk_dir / "audio"
    audio_dir.mkdir(exist_ok=True)
    cache_path = audio_dir / ".cache.json"

    bib_path = Path(args.bib).resolve() if args.bib else talk_dir / "references.bib"
    bib_lookup = load_bib_lookup(bib_path) if bib_path.exists() else {}

    _, slides = parse_qmd(qmd_path)
    if not slides:
        print("Error: no slides parsed.", file=sys.stderr)
        return 1

    # Override voice settings from args
    settings = dict(DEFAULT_VOICE_SETTINGS)
    if args.stability is not None:
        settings["stability"] = args.stability
    if args.similarity_boost is not None:
        settings["similarity_boost"] = args.similarity_boost
    if args.style is not None:
        settings["style"] = args.style

    only_set = parse_only_spec(args.only) if args.only else None

    # Prepare cleaned text per slide
    prepared = []
    total_chars = 0
    for s in slides:
        if only_set is not None and s.index not in only_set:
            continue
        cleaned = clean_text(s.notes, bib_lookup)
        if not cleaned.strip():
            continue
        prepared.append({
            "slide": s,
            "text": cleaned,
            "chars": len(cleaned),
        })
        total_chars += len(cleaned)

    if not prepared:
        print("No slides with narratable content (after cleaning).")
        return 0

    # Dry-run: report and exit
    if args.dry_run:
        print(f"{'Slide':<6} {'Title':<40} {'Chars':>8}")
        print("-" * 60)
        for p in prepared:
            s = p["slide"]
            print(f"{s.index:02d}     {s.title[:40]:<40} {p['chars']:>8}")
        print("-" * 60)
        print(f"Total chars: {total_chars:,}")
        print(f"Estimated cost on Creator plan ($22/100k chars): ${total_chars/100_000 * 22:.2f}")
        return 0

    # Get voice and API client
    api_key = get_api_key()
    voice_cfg = get_voice_config()
    voice_id = voice_cfg["VOICE_ID"]
    print(f"→ Voice: {voice_cfg.get('VOICE_NAME', 'unnamed')} ({voice_cfg.get('VOICE_TYPE', '?')}, id={voice_id})")
    print(f"→ Model: {args.model}")
    print(f"→ Settings: {settings}")

    try:
        from elevenlabs import ElevenLabs
    except ImportError:
        print("Error: `elevenlabs` package not installed. Run: pip install elevenlabs", file=sys.stderr)
        return 1
    client = ElevenLabs(api_key=api_key)

    # Load cache
    cache = {} if args.force else load_cache(cache_path)
    char_counts = {}
    generated = 0
    skipped = 0
    failed = []

    for p in prepared:
        s = p["slide"]
        out_path = audio_dir / f"slide_{s.index:03d}.mp3"
        h = content_hash(p["text"], settings, args.model)
        cache_key = f"slide_{s.index:03d}"
        if not args.force and cache.get(cache_key) == h and out_path.exists():
            print(f"  [{s.index:02d}] skip (unchanged): {s.title[:50]}")
            skipped += 1
            char_counts[cache_key] = p["chars"]
            continue

        print(f"  [{s.index:02d}] generating: {s.title[:50]} ({p['chars']} chars)...")
        try:
            generate_audio(
                client=client,
                text=p["text"],
                voice_id=voice_id,
                model=args.model,
                settings=settings,
                output_format=args.output_format,
                output_path=out_path,
            )
            cache[cache_key] = h
            char_counts[cache_key] = p["chars"]
            generated += 1
            # Small delay to avoid rate-limiting
            time.sleep(0.5)
        except Exception as e:
            print(f"       ✗ failed: {e}", file=sys.stderr)
            failed.append((s.index, str(e)))
            continue

    save_cache(cache_path, cache)
    (audio_dir / "char_counts.json").write_text(json.dumps(char_counts, indent=2))

    # Summary
    print()
    print(f"Generated: {generated}")
    print(f"Skipped:   {skipped}")
    if failed:
        print(f"Failed:    {len(failed)}")
        for idx, err in failed:
            print(f"  [{idx:02d}] {err}")
    print(f"Total billable chars this run: {sum(char_counts.values()):,}")
    print(f"\nNext: python stitch_audio.py {audio_dir}")
    return 0 if not failed else 2


if __name__ == "__main__":
    sys.exit(main())
