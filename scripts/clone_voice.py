#!/usr/bin/env python3
"""
clone_voice.py — One-time voice cloning setup via ElevenLabs API.

Usage:
    # IVC (Instant Voice Clone) — 1-2 min sample
    python clone_voice.py --sample sample.mp3 --name "fredric-ivc"

    # PVC (Professional Voice Clone) — 30+ min of samples
    python clone_voice.py --mode pvc --samples recordings/ --name "fredric-pvc"

    # Show currently configured voice
    python clone_voice.py --show

    # Replace current voice with a new clone
    python clone_voice.py --sample new_sample.mp3 --name "fredric-v2" --replace

Reads:  ~/.config/make-slides/.env (ELEVENLABS_API_KEY)
Writes: ~/.config/make-slides/voice.env (VOICE_ID, VOICE_TYPE, VOICE_NAME, VOICE_CREATED)
"""

from __future__ import annotations
import argparse
import os
import sys
from datetime import date
from pathlib import Path


CONFIG_DIR = Path.home() / ".config" / "make-slides"
API_KEY_FILE = CONFIG_DIR / ".env"
VOICE_FILE = CONFIG_DIR / "voice.env"


def load_api_key() -> str:
    """Read ELEVENLABS_API_KEY from .env, else from environment."""
    if API_KEY_FILE.exists():
        for line in API_KEY_FILE.read_text().splitlines():
            line = line.strip()
            if line.startswith("ELEVENLABS_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    env_key = os.environ.get("ELEVENLABS_API_KEY")
    if env_key:
        return env_key
    raise RuntimeError(
        f"ELEVENLABS_API_KEY not found. Add it to {API_KEY_FILE}:\n"
        f"  echo 'ELEVENLABS_API_KEY=sk_xxx...' > {API_KEY_FILE}\n"
        f"  chmod 600 {API_KEY_FILE}"
    )


def write_voice_config(voice_id: str, voice_type: str, voice_name: str) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    content = (
        f"VOICE_ID={voice_id}\n"
        f"VOICE_TYPE={voice_type}\n"
        f"VOICE_NAME={voice_name}\n"
        f"VOICE_CREATED={date.today().isoformat()}\n"
    )
    VOICE_FILE.write_text(content)
    try:
        os.chmod(VOICE_FILE, 0o600)
    except Exception:
        pass


def read_voice_config() -> dict:
    if not VOICE_FILE.exists():
        return {}
    out = {}
    for line in VOICE_FILE.read_text().splitlines():
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def clone_ivc(client, sample_paths: list[Path], name: str, description: str = "") -> str:
    """Create an Instant Voice Clone. Returns voice_id."""
    if not sample_paths:
        raise ValueError("At least one sample file required.")
    for p in sample_paths:
        if not p.exists():
            raise FileNotFoundError(f"Sample not found: {p}")

    print(f"→ Uploading {len(sample_paths)} sample(s) to ElevenLabs for IVC...")
    files = [open(str(p), "rb") for p in sample_paths]
    try:
        voice = client.voices.ivc.create(
            name=name,
            files=files,
            description=description or "Academic presentation narration voice",
        )
    finally:
        for f in files:
            f.close()

    voice_id = getattr(voice, "voice_id", None) or voice.get("voice_id")
    if not voice_id:
        raise RuntimeError(f"Unexpected API response: {voice}")
    return voice_id


def clone_pvc(client, sample_paths: list[Path], name: str, description: str = "") -> str:
    """Create a Professional Voice Clone. Returns voice_id (may require async processing).

    PVC API mechanics have changed across ElevenLabs SDK versions. This function
    tries the most common path and surfaces errors clearly if the SDK differs.
    """
    if not sample_paths:
        raise ValueError("At least one sample file required.")
    total_size = sum(p.stat().st_size for p in sample_paths)
    print(f"→ Uploading {len(sample_paths)} sample(s), {total_size/1e6:.1f} MB total, for PVC...")
    print("  Note: PVC processing runs asynchronously (hours). Poll the dashboard for status.")

    files = [open(str(p), "rb") for p in sample_paths]
    try:
        # Newer SDK path
        try:
            voice = client.voices.pvc.create(
                name=name,
                files=files,
                description=description or "Academic presentation narration voice (PVC)",
            )
        except AttributeError:
            # Older SDK may use voices.add with a flag
            voice = client.voices.add(
                name=name,
                files=files,
                description=description or "Academic presentation narration voice (PVC)",
                labels={"type": "pvc"},
            )
    finally:
        for f in files:
            f.close()

    voice_id = getattr(voice, "voice_id", None) or voice.get("voice_id")
    if not voice_id:
        raise RuntimeError(f"Unexpected API response: {voice}")
    return voice_id


def get_client():
    try:
        from elevenlabs import ElevenLabs
    except ImportError:
        print("Error: `elevenlabs` package not installed. Run:\n  pip install elevenlabs")
        sys.exit(1)
    api_key = load_api_key()
    return ElevenLabs(api_key=api_key)


def collect_pvc_samples(dir_path: Path) -> list[Path]:
    """Walk a directory for MP3/WAV files to use as PVC training."""
    if not dir_path.exists() or not dir_path.is_dir():
        raise FileNotFoundError(f"Directory not found: {dir_path}")
    audio_files = []
    for ext in ("*.mp3", "*.wav", "*.m4a", "*.flac"):
        audio_files.extend(sorted(dir_path.glob(ext)))
    if not audio_files:
        raise RuntimeError(f"No audio files (mp3/wav/m4a/flac) found in {dir_path}")
    return audio_files


def main():
    ap = argparse.ArgumentParser(description="Clone a voice via ElevenLabs API.")
    mode_group = ap.add_mutually_exclusive_group()
    mode_group.add_argument("--show", action="store_true", help="Display current voice config")
    mode_group.add_argument("--sample", help="Path to IVC audio sample (1-2 min)")
    mode_group.add_argument("--samples", help="Directory of audio files for PVC")

    ap.add_argument("--mode", choices=["ivc", "pvc"], default="ivc",
                    help="Cloning mode (default: ivc). Use pvc with --samples dir/")
    ap.add_argument("--name", help="Voice name (required for clone operations)")
    ap.add_argument("--description", default="", help="Voice description")
    ap.add_argument("--replace", action="store_true",
                    help="Overwrite existing voice config without confirmation")
    args = ap.parse_args()

    if args.show:
        cfg = read_voice_config()
        if not cfg:
            print(f"No voice configured. Run clone_voice.py --sample ... to set up.")
            return 0
        print(f"Current voice config ({VOICE_FILE}):")
        for k, v in cfg.items():
            print(f"  {k} = {v}")
        return 0

    # Must have sample or samples
    if not args.sample and not args.samples:
        ap.print_help()
        return 1

    if not args.name:
        print("Error: --name is required for cloning.")
        return 1

    # Check existing voice
    existing = read_voice_config()
    if existing and not args.replace:
        print(f"A voice is already configured:")
        for k, v in existing.items():
            print(f"  {k} = {v}")
        print(f"\nRe-run with --replace to overwrite. Aborting.")
        return 1

    client = get_client()

    if args.sample:
        # IVC path
        samples = [Path(args.sample).expanduser().resolve()]
        print(f"Mode: Instant Voice Clone (IVC)")
        voice_id = clone_ivc(client, samples, args.name, args.description)
        voice_type = "ivc"
    else:
        # PVC path
        samples = collect_pvc_samples(Path(args.samples).expanduser().resolve())
        total_sec_estimate = sum(p.stat().st_size for p in samples) / (128_000 / 8)  # rough: 128kbps MP3
        print(f"Mode: Professional Voice Clone (PVC)")
        print(f"Found {len(samples)} audio file(s), estimated ~{total_sec_estimate/60:.0f} min total")
        if total_sec_estimate < 30 * 60:
            print(f"  ⚠ ElevenLabs recommends 30+ minutes for PVC. You have less.")
            confirm = input("Continue anyway? [y/N] ").strip().lower()
            if confirm != "y":
                return 1
        if args.mode != "pvc":
            print(f"  ⚠ You passed --samples but --mode is '{args.mode}'. Using PVC path.")
        voice_id = clone_pvc(client, samples, args.name, args.description)
        voice_type = "pvc"

    write_voice_config(voice_id, voice_type, args.name)
    print(f"\n✓ Voice cloned successfully.")
    print(f"  voice_id:   {voice_id}")
    print(f"  voice_type: {voice_type}")
    print(f"  config:     {VOICE_FILE}")
    if voice_type == "pvc":
        print(f"\n  Note: PVC training runs asynchronously on ElevenLabs' side.")
        print(f"  Check status at https://elevenlabs.io/app/voice-lab")
    return 0


if __name__ == "__main__":
    sys.exit(main())
