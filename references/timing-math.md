# Timing Math

## Core formula

```
target_duration_min × wpm = total_word_budget
total_word_budget = sum of speaker notes word counts across all slides
```

## Default speaker rates (wpm) — language matters

| Language | Typical academic rate | Range |
|---|---|---|
| English (L1 speaker) | 160 | 140–180 |
| English (L2 speaker, fluent) | 140 | 120–160 |
| English (L2 speaker, careful) | 120 | 100–140 |
| Mandarin Chinese | 180 (字/min) | 160–220 |

**For Fredric specifically**: default English rate **140 wpm** until a calibrated
value is available. Mandarin uses 字 (characters), not words — treat separately.

If you have not calibrated, read `pace-calibration.md` and run a 2-minute sample
recording to get the real number.

## Word budget per slide

For a 30-minute English talk at 140 wpm:

```
30 × 140 = 4,200 words total budget
```

Subtract overhead slides (typically 120–180 seconds):

- Title slide: ~15 sec = ~35 words
- Outline slide: ~45 sec = ~105 words
- Thank-you / Q&A: ~15 sec = ~35 words
- References slide: 0 sec (skipped in narration)

Effective content budget: ~4,025 words spread across the content slides.

If you have 20 content slides, that's ~200 words per slide average, with
substantial variance — methods slides need more, transition slides less.

## Per-slide word budget heuristic

| Slide type | Word budget | Reason |
|---|---|---|
| Title | 20–40 | Introduce self, affiliation, title |
| Outline | 80–120 | Walk through 4–6 bullet points briefly |
| Background (per slide) | 150–250 | Setting context, citing prior work |
| Aim | 40–80 | One clear sentence plus brief elaboration |
| Methods (per slide) | 200–350 | Precision matters; don't rush |
| Results (per slide) | 150–300 | Numbers + interpretation |
| Discussion (per slide) | 200–300 | Context + limitations + implications |
| Take-home | 30–60 | One sentence, repeated for emphasis |
| Thank-you / Q&A | 20–40 | Brief |

## Validation tolerance

A slide is "on budget" if its actual word count is within **±15%** of target.

- Under-budget by >15%: slide is probably thin — expand the script or drop the slide
- Over-budget by >15%: slide will run long — trim or split

## Mixed English + Chinese talks

Count words separately:

```
duration_total = (english_words / english_wpm) + (chinese_chars / chinese_cpm)
```

where `cpm` = characters per minute. For Fredric, default Mandarin rate is
**180 cpm** (moderate academic pace).

`check_timing.py` handles this automatically by regex-detecting CJK characters
and splitting the word count accordingly.

## A practical worked example

**Target**: 30-min English talk at 140 wpm.
**Total budget**: 4,200 words.
**Slides planned**: 22 (title + outline + 18 content + thank-you + references).

Breakdown:

| Slide # | Type | Budget (words) |
|---|---|---|
| 1 | Title | 30 |
| 2 | Outline | 100 |
| 3–4 | Background | 200 each = 400 |
| 5 | Aim | 60 |
| 6–9 | Methods | 280 each = 1,120 |
| 10–13 | Results | 250 each = 1,000 |
| 14–17 | Discussion | 260 each = 1,040 |
| 18 | Take-home | 50 |
| 19 | Thank-you | 30 |
| 20–22 | References / backup / buffer | 0 (not narrated) |

Total: 3,830 words — 370 words under budget, giving ~2.5 minutes of buffer for
natural pauses, laughter, interruptions. This is the sweet spot.

## Rules of thumb

- **Always leave 10% buffer**: audiences interrupt, demos glitch, jokes land slow
- **Never design to 100% of target**: you'll run over
- **Round down in doubt**: a talk that ends 2 minutes early is respected; one that runs 2 minutes long is resented
