# Pace Calibration

## Why calibrate

Default wpm values are estimates. Your real speaking rate depends on language
fluency, microphone anxiety, slide complexity, and personal style. A 10% error
in wpm estimation translates to a 3-minute error on a 30-minute talk, which is
the difference between finishing comfortably and getting cut off mid-slide.

## One-time calibration (10 minutes of your time)

### Method 1: Record a real segment (recommended)

1. Pick a 2-minute stretch of an existing talk you've given — one where you felt
   the pace was natural. Use an old recording if you have one, or record a fresh
   sample by reading a paper abstract aloud at your natural conference pace.
2. Transcribe it (or ask Claude to help if you upload the audio).
3. Count words (English) or characters (Chinese).
4. Divide by minutes.

```
wpm = word_count / duration_in_minutes
```

### Method 2: Timed reading (backup)

1. Copy a 300-word English paragraph from a methods section of one of your
   papers.
2. Read it aloud at your natural conference pace while timing yourself.
3. Calculate: `wpm = 300 / (seconds_taken / 60)`

Do both English and Chinese if you present in both languages.

## Storing the calibrated value

Save to `~/.config/make-slides/pace.env`:

```
ENGLISH_WPM=138
MANDARIN_CPM=175
CALIBRATED_DATE=2026-04-19
```

`check_timing.py` reads this file automatically if it exists, else falls back to
defaults (English 140 wpm, Mandarin 180 cpm).

## Re-calibration

Re-calibrate if:

- You've been practicing specifically on speaking pace
- You're giving a talk in a new context (conference with strict timing vs.
  casual lab meeting)
- It's been more than a year since last calibration
- You notice consistent drift (timing reports off by >10%)

## Slide-specific adjustments

Some slide types consistently run slower than the baseline rate:

| Slide type | Multiplier |
|---|---|
| Methods with equations | 0.85 (you will slow down) |
| Results with a complex figure | 0.85 |
| Anything where you plan to point at the screen | 0.9 |
| Simple bullet-point slide | 1.0 |
| Conclusion / take-home | 0.9 (you want emphasis pauses) |

`check_timing.py` applies these automatically based on slide content
(presence of `FIGURE_PLACEHOLDER:`, `$...$` math, etc.).

## A note on non-native English

If English is an L2 and you're giving an international conference talk,
**budget 10–15% more time than the calibrated number suggests**. Q&A in
particular will consume time you didn't plan for, because:

- You'll parse each question more slowly
- You'll sometimes ask for clarification
- Your answers will be more deliberate

This is not a flaw — it's a reality. Account for it in the total duration
budget rather than trying to speak faster.
