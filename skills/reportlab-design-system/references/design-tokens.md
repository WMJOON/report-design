# Design token contract

Edit only the values declared in `assets/design-tokens.yaml`. The renderer rejects missing, additional, or invalid token fields before creating a PDF.

## Root groups

| Group | Purpose |
|---|---|
| `font_family` | Select a supported registered Korean font family. |
| `color_palette` | Set the eight required semantic colours. |
| `diagram_palette` | Optional eight-token editorial palette for `diagram` components (`paper`, `paper_2`, `ink`, `muted`, `soft`, `rule`, `accent`, `accent_tint`). Defaults cleanly from `color_palette` when omitted. |
| `typography.document` | Set A4 text sizes and vertical rhythm. |
| `typography.presentation` | Set 16:9 slide text sizes and vertical rhythm. |
| `spacing` | Set component, column, row, and paragraph gaps. |

## Editorial preset (`assets/design-tokens-editorial.yaml`)

Use `assets/design-tokens-editorial.yaml` for editorial coursebooks, handbooks, and diagrams styled after `cathrynlavery/diagram-design` (navy `#17365D` headings, burnt-tangerine `#BF4520` focal accent, white-smoke `#F5F5F5` diagram paper, jet-black `#2D3142` ink, blue-slate `#4F5D75` muted arrows). When `diagram_palette` is declared, the validator enforces WCAG contrast against `paper`: `ink` >= 7.0:1, `accent` >= 4.5:1, `muted` >= 4.5:1, and `soft` >= 4.5:1.

## Typography roles

Both media groups require the same six roles.

| Role | Used for |
|---|---|
| `title` | Document title or slide title (`#`, H1). |
| `section` | Section heading (`##`, H2) and default component titles. |
| `subsection` | Subsection heading (`###`, H3) and callout labels. |
| `body` | Body copy and title subtitles. |
| `small` | Eyebrows, table and `numbered_items` cell text, metric labels, captions. |
| `metric` | Large metric values. |

Each role requires four point-based values:

```yaml
section:
  size: 13.5
  leading: 18
  space_before: 7
  space_after: 5
```

- `size`: font size in points, from 5 to 72.
- `leading`: baseline-to-baseline line height in points. Keep it greater than or equal to `size`.
- `space_before`: whitespace before the text flowable in points.
- `space_after`: whitespace after the text flowable in points.

Maintain `title > section > subsection > body > small` within each medium. `metric` is independent of that hierarchy.

## Spacing roles

| Key | Purpose |
|---|---|
| `accent_inset` | Left inset after an accent rule. |
| `column_gap` | Gap between columns in the same row. |
| `document_row_gap` | Gap between A4 rows. |
| `presentation_row_gap` | Gap between slide rows. |
| `paragraph_gap` | Gap between blank-line-separated body paragraphs. |

All spacing values use points and accept values from 0 to 72. Increase spacing conservatively and render every page after a change; larger type and gaps can increase the PDF page count or cause a component to exceed the fixed canvas.
