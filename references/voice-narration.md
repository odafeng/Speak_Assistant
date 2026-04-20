# Voice Narration — ElevenLabs

## When to invoke Phase 7

Run narration only after:

1. `talk.qmd` has been validated by `check_timing.py` — no slides >15% over budget
2. User has reviewed the script content (not just structure) — TTS is billed per
   character, so regenerating after text edits wastes quota
3. Voice is cloned and stored (see "First-time voice setup" below)

## Decision: IVC vs PVC

| Mode | Audio input needed | Quality | Plan required | Time to clone |
|---|---|---|---|---|
| IVC (Instant) | 1–2 min clean | Good — sufficient for rehearsal | Starter+ | <1 min |
| PVC (Professional) | 30 min minimum; 2–3 hrs optimal | Studio-grade, near-indistinguishable | Creator+ | Hours of processing |

**Recommendation for Fredric**: start with IVC, use it for rehearsal audio.
Collect clean recordings from real talks over 6–12 months (CARS, HAI, domestic
talks). When you have 1+ hour of high-quality clean audio, upgrade to PVC for
async delivery content (teaching videos, recorded talks).

## First-time voice setup

### Prerequisites

1. ElevenLabs account (Creator plan $22/mo recommended)
2. API key from https://elevenlabs.io/app/settings/api-keys
3. Save API key:

```bash
mkdir -p ~/.config/make-slides
echo "ELEVENLABS_API_KEY=sk_xxx..." > ~/.config/make-slides/.env
chmod 600 ~/.config/make-slides/.env
```

### IVC setup

Record or locate 1–2 minutes of clean audio:

- **Microphone**: at least a decent USB condenser (Rode NT-USB, AT2020USB+)
- **Environment**: quiet room, no air conditioning hum, no reverb
- **Content**: read a medical paper abstract aloud in your natural conference pace
- **Format**: MP3 at 128 kbps or better, or WAV
- **Duration**: 60–120 seconds ideal
- **Tone**: consistent — do not switch between serious and casual mid-sample

Then run:

```bash
python scripts/clone_voice.py --sample path/to/sample.mp3 --name "fredric-ivc"
```

This uploads to ElevenLabs, gets a `voice_id`, and saves to
`~/.config/make-slides/voice.env`.

### PVC setup (later, when you have enough audio)

Collect 1–3 hours of clean recordings:

- Same quality standards as IVC but much more volume
- Can be multiple files — as long as they're all you, in similar quality
- Consistency of tone and microphone matters more than variety

Run:

```bash
python scripts/clone_voice.py --mode pvc --samples dir/of/recordings/ --name "fredric-pvc"
```

ElevenLabs will process this asynchronously (hours, not minutes). The script
will poll for completion and update `voice.env` when ready.

## Recording a clean IVC sample — script for Fredric

Read this aloud in your natural conference pace. Copy into a recording app,
hit record, read, save as MP3.

> "Good afternoon. I'm Shih-Feng Huang, a colorectal surgeon at Kaohsiung
> Veterans General Hospital. Today I will present our recent work on surgical
> difficulty indexing for robotic total mesorectal excision. The motivation
> for this study was straightforward. Despite widespread adoption of robotic
> platforms, we lack objective metrics to characterize the difficulty of a
> given case preoperatively. Without such metrics, surgeon learning curves
> are difficult to compare, and risk-adjusted outcome reporting remains
> problematic. We retrospectively analyzed three hundred consecutive cases
> from our institutional database. Outcomes of interest included operative
> time, conversion rate, and thirty-day morbidity. We used random forest
> regression to identify preoperative features predictive of difficulty,
> then validated the resulting index on an external cohort from a partner
> institution. Our findings suggest that pelvic morphometric variables,
> measured on routine staging CT, contribute substantially to difficulty
> prediction. I will walk through the methods, results, and implications
> over the next twenty minutes."

This sample is about 180 words, reads in roughly 75 seconds at 140 wpm —
within the IVC recommended range.

## Model selection

`narrate.py` defaults to **`eleven_multilingual_v2`** for these reasons:

- **Supports English and Mandarin** in the same voice clone without retraining
- **Long-form stable** — voice doesn't drift over paragraphs
- **Good pacing** — naturally inserts micro-pauses at punctuation

Alternatives (override with `--model`):

| Model | Use case |
|---|---|
| `eleven_multilingual_v2` | Default — long-form, multilingual |
| `eleven_v3` | **Recommended for Mandarin-heavy talks** — significantly better tonal accuracy than v2. Slower to generate but worth it for Chinese. |
| `eleven_flash_v2_5` | Low-latency (~75ms), slightly lower quality — for real-time agents, not narration |
| `eleven_turbo_v2_5` | Cheaper per character, faster, slight quality trade-off |

## Voice settings defaults

| Parameter | Default | Range | Effect |
|---|---|---|---|
| `stability` | 0.5 | 0–1 | Lower = more expressive variation; higher = robotic consistency |
| `similarity_boost` | 0.75 | 0–1 | How closely to match your sample |
| `style` | 0.0 | 0–1 | How much stylistic exaggeration to apply |
| `use_speaker_boost` | `true` | bool | Improves clarity on long-form narration |

These are tuned for academic presentation delivery — steady, intelligible, not
dramatic. If a specific talk needs more energy (e.g., a pitch, a keynote),
override per-call:

```bash
python scripts/narrate.py talk.qmd --stability 0.35 --style 0.2
```

## Text cleaning for TTS — what gets stripped

Before sending speaker notes to TTS, `narrate.py` runs these cleaning rules in
order:

1. **YAML frontmatter**: stripped entirely (never reaches TTS)
2. **Slide titles (`##`, `#`)**: not in `{.notes}` blocks, ignored by design
3. **`FIGURE_PLACEHOLDER:` lines**: stripped entirely — engineering markers
4. **Code fences (` ``` ... ``` `)**: stripped entirely
5. **Inline code (`` `...` ``)**: backticks removed, content kept
6. **`@citekey` citations**: resolved to "(Author et al., YEAR)" if BibTeX
   available, else stripped
7. **LaTeX math (`$...$`, `$$...$$`)**:
   - Simple expressions → spoken form (e.g., `$p < 0.001$` → "p less than
     zero point zero zero one")
   - Complex expressions → stripped with a warning
8. **URLs (`http://...`)**: stripped
9. **Markdown emphasis (`**bold**`, `*italic*`, `__bold__`)**: formatting
   markers stripped, content kept
10. **Multiple spaces/newlines**: collapsed to single space
11. **Parenthetical asides in all caps** (`(TODO: ...)`): stripped

See `scripts/text_cleaner.py` for the exact regex patterns. To preview cleaned
output without calling the API:

```bash
python scripts/text_cleaner.py talk.qmd --preview
```

## Mixed-language handling

`eleven_multilingual_v2` handles English-in-Chinese-sentence and vice versa.
No special tagging needed:

> "這篇 paper 的 primary outcome 是 disease-free survival，at three years 的
> hazard ratio 是 zero point seven two。"

This renders naturally with the multilingual voice. Some tips:

- Numbers in mixed sentences: write them out in the language of the surrounding
  clause (i.e., "zero point seven two" not "0.72" when embedded in English;
  "零點七二" when embedded in Chinese — but the model handles both fine)
- Proper nouns stay in their original language
- Do not insert `{lang=en}` or `{lang=zh}` tags — the model infers from context

## Output files

For a 20-slide talk:

```
<talk_folder>/audio/
├── slide_001.mp3
├── slide_002.mp3
├── ...
├── slide_020.mp3
├── talk.mp3                 # stitched with 1.5s silence between slides
├── audio_config.json        # Reveal.js audio-slideshow mapping
└── timing_actual.md         # actual duration per slide + drift report
```

## Drift reporting

After narration, `narrate.py` measures the actual duration of each generated MP3
and compares to the word-count prediction from `check_timing.py`. Slides that
are >10% off appear in `timing_actual.md`:

```markdown
# Timing Drift Report

Total predicted: 29:15
Total actual:    30:48
Drift:           +1:33 (+5.3%)

## Per-slide drift

| Slide | Predicted | Actual | Drift |
|---|---|---|---|
| 06 Methods | 1:50 | 2:12 | +22s (+20%) ⚠ |
| 11 Results primary | 2:05 | 2:08 | +3s (+2.4%) |
| 14 Discussion 1 | 1:40 | 1:59 | +19s (+19%) ⚠ |

## Slides flagged

- Slide 06: consider trimming the methods description
- Slide 14: may need to split into two slides
```

Use this report to iterate: trim content, re-render `.qmd`, re-narrate only the
changed slides (the script detects unchanged slides and skips them to save
quota).

## Reveal.js integration

`stitch_audio.py` produces `audio_config.json` compatible with the
[Reveal.js audio-slideshow plugin](https://github.com/rajgoel/reveal.js-plugins):

```json
{
  "slides": [
    {"index": 0, "audio": "audio/slide_001.mp3", "duration": 15.2},
    {"index": 1, "audio": "audio/slide_002.mp3", "duration": 42.8},
    ...
  ]
}
```

To embed in the rendered HTML, `render.sh` adds a small `<script>` block that
loads the plugin. See `assets/reveal_audio_config.html` for the exact snippet.

## Cost management

ElevenLabs bills per character. A 30-minute English talk ≈ 4,500 words ≈
27,000 characters ≈ **27% of a Creator plan's monthly quota** (100k chars).

Tips:

- **Never narrate a draft**: wait until the text is final
- **Use the `--dry-run` flag** on `narrate.py` to get character count without
  generating audio
- **Narrate incrementally**: `narrate.py` caches per-slide outputs and only
  regenerates slides whose text has changed (by content hash)
- **Free regeneration**: ElevenLabs gives 2 free regenerations per identical
  generation — useful if the first render has artifacts

## Upgrade path: IVC → PVC

When you accumulate enough high-quality recordings (1+ hour):

1. Collect recordings to a single directory
2. Run `clone_voice.py --mode pvc --samples dir/ --name "fredric-pvc"`
3. Wait for ElevenLabs to finish processing (hours)
4. `clone_voice.py` updates `voice.env` with the new `VOICE_ID` and
   `VOICE_TYPE=pvc`
5. All subsequent `narrate.py` calls automatically use the PVC voice
6. Old IVC voice remains in your ElevenLabs account — can be deleted via
   dashboard if desired

No code changes needed — the skill reads `voice.env` and uses whatever voice
is current.

## Troubleshooting

**"Voice sounds robotic on long paragraphs"**
→ Lower stability to 0.35; split long notes into shorter sentences

**"Pronunciation of medical terms is wrong"**
→ Add explicit phonetic spelling: "laparoscopic" might come out fine, but
"anastomosis" sometimes sounds like "a-na-sto-mo-sis". Override in the script:

```markdown
::: {.notes}
The anastomotic leak rate was 4.2 percent. [anastomotic pronounced "a-NAS-to-MO-tic"]
:::
```

Actually, don't do this — instead, just re-record the affected slide and
ElevenLabs will usually get it right the second time. The `[bracketed aside]`
would itself be read aloud.

**"Chinese tones are off / sounds like ABC accent"**
→ Use `--model eleven_v3` instead of the default `multilingual_v2`. The v3 model
has substantially better tonal accuracy and prosody for Mandarin. For any talk
that is primarily in Chinese, **always use v3 globally** rather than per-slide.
Also replace rare/complex characters with phonetically simpler homophones
(e.g., 痺→必, 菸→煙, 併→并, 瘻→廔) to avoid mispronunciation.

**"Voice sounds different across slides"**
→ Rare with IVC, more common after you've had the voice for months. Re-clone
from a fresh sample.
