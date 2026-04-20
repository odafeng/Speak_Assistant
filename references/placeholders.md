# Placeholder Conventions

## Why placeholders

Making real figures is the user's job (they have the data, the domain judgment,
and the aesthetic preferences). Claude's job is to identify *where* a figure
belongs and *what it should convey*. Placeholders let you separate these
concerns cleanly.

## Syntax

Always use this exact prefix so placeholders are greppable and so `narrate.py`
can skip them during TTS:

```
FIGURE_PLACEHOLDER: <description>, <aspect ratio>, <size hint>
```

### Examples

```
FIGURE_PLACEHOLDER: KM curve for primary outcome with risk table, 16:9, full slide width

FIGURE_PLACEHOLDER: forest plot of secondary outcomes (HR with 95% CI), 16:9, ~80% slide width

FIGURE_PLACEHOLDER: ROC curve for external validation, 1:1, ~50% slide width

FIGURE_PLACEHOLDER: study flow diagram (CONSORT-style), 3:2, full slide width

FIGURE_PLACEHOLDER: baseline characteristics table, 16:9, full slide width, 10pt body font
```

### Rules

- **Description must be specific enough to generate the figure** — not "a chart"
  but "KM curve for primary outcome with risk table below"
- **Aspect ratio helps the user plan the render** — common options: 16:9, 4:3,
  1:1, 3:2
- **Size hint refers to slide real estate** — "full slide width", "~60% slide
  width", "~50% × ~50%" for dashboards

## When to use tables vs figures

- **Table**: <5 rows, specific numbers that matter
- **Figure**: trends, distributions, comparisons, anything with >5 data points

## Placement on slide

Quarto Reveal.js handles layout with `::: {.columns}` and `::: {.column}`. When
you want a figure next to text:

```
::: {.columns}
::: {.column width="60%"}
FIGURE_PLACEHOLDER: KM curve primary outcome, 16:9, column width
:::
::: {.column width="40%"}
**Key numbers**

- HR 0.72 (95% CI 0.58–0.89)
- *p* = 0.003
- Median follow-up 3.2 yrs
:::
:::
```

## Replacing placeholders (the user's final step)

When the real figure is ready:

1. Save the image to `<talk_folder>/figures/slide_05_km_plot.png`
2. In `talk.qmd`, replace the placeholder line:

```markdown
FIGURE_PLACEHOLDER: KM curve for primary outcome with risk table, 16:9, full slide width
```

with:

```markdown
![](figures/slide_05_km_plot.png){fig-align="center" width="90%"}
```

Claude can do the string replacement via `str_replace` once the user points to
the figure files.

## How `narrate.py` handles placeholders

During TTS, lines starting with `FIGURE_PLACEHOLDER:` are **stripped entirely**
— they are engineering markers, not content the audience should hear.

If the speaker notes describe the figure's content (e.g., "This curve shows a
separation at 12 months..."), that language lives inside `::: {.notes}` and
will be narrated as-is.
