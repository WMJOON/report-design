# Markdown Authoring & `{layout, theme}.ttl` Guide

`scripts/render_md.py` transforms any Markdown (`.md`) file — including Obsidian notes and DDS-rendered Markdown with `<!-- dds {...} -->` annotations — into an A4 Document PDF or 16:9 Slide Deck using orthogonal **`layout/*.ttl`** and **`theme/*.ttl`** files.

## 1. Orthogonal `{layout, theme}.ttl` contract

| File | Owns | Customisable? |
|---|---|---|
| `assets/layout/document.ttl` | A4 canvas, margins, spacing, **fixed hierarchical headings** (`H1 > H2 > H3 > H4 > Body > Small`) | Fixed system standard |
| `assets/layout/slide.ttl` | 16:9 canvas, margins, spacing, **fixed slide headlines** (`Cover > Headline > Subhead > Body > Small`) | Fixed system standard |
| `assets/theme/editorial.ttl` / `corporate.ttl` | `rd:fontFamily`, document palette (8 hex), diagram palette (8 hex), `rd:defaultFooterRight` | Brand-customisable (WCAG validated) |

`scripts/ttl_loader.py` rejects any `theme/*.ttl` that defines typography roles, ensuring typography never drifts when switching themes.

## 2. Heading vs. Headline rules

- **Document (`--layout document`)**:
  - `title` in frontmatter or `#` renders as `H1` (`20.5pt Bold`, at most once per document).
  - `##` → `H2` (`13.5pt Bold`), `###` → `H3` (`10.5pt SemiBold`), `####` → `H4` (`9.5pt SemiBold`).
  - Level skipping (e.g. `H1 → H3` without `H2`, or `H2 → H4` without `H3`) is rejected before rendering.
- **Slide (`--layout slide`)**:
  - Separate slides with `---`.
  - Placing `---` immediately after frontmatter renders Slide 1 as a dedicated **Editorial Cover Slide** (`Cover 32pt Bold`, vertical accent bar, centered composition).
  - Every content slide **must have exactly one `#` or `##` headline**, rendered via `SlideHeaderFlowable` (`20.5pt Bold`) anchored at a **fixed Y reading line** regardless of whether an `eyebrow` is present.
  - A paragraph placed directly under the headline renders as the slide **Lead** (`12pt`, muted) — a one- or two-sentence summary before the visual. Any other block in between makes it a normal body paragraph.
  - Use `###` for optional internal `Subhead` (`12.5pt SemiBold`). Slides missing a headline or containing multiple headlines are rejected before rendering.

## 3. Document metadata (optional frontmatter)

```markdown
---
eyebrow: DOCUMENT EYEBROW
title: 문서 제목
subtitle: 부제목
footer_left: 좌측 푸터 라벨
footer_right: 2099.12.31
---
```

## 4. Markdown syntax mapping

| Markdown syntax | Rendered visual |
|---|---|
| `## EYEBROW :: 제목` or `<!-- eyebrow: ... -->` + `## 제목` | Accent eyebrow + H2 (Document) or SlideHeadline (Slide) |
| `---` | Thin horizontal rule (Document) or slide break (Slide) |
| `<!-- pagebreak -->` | Explicit page break (Document; also accepted in Slide) |
| frontmatter `section_break: fit` (or `--section-break fit`) | Document: a `#`/`##` section that would overflow the current page starts on a new page; sections that fit share the page. A section longer than a page starts on a fresh page and continues across pages |
| frontmatter `section_break: h2` (or `--section-break h2`) | Document: every `#`/`##` section after the first starts on a new page; `h3` also breaks at `###`. A `---` rule right before the heading is dropped and an explicit pagebreak is not doubled |
| `문장.[^1]` + `[^1]: 정의` | Footnote: superscript marker, definitions as a small list where they are written (see "Footnotes" below) |
| `> [!decision] 제목` | Dark-navy left badge box |
| `> [!hypothesis] 제목` | Accent-bordered tinted proposition box |
| `> [!important\|note\|tip] 제목` or `> ...` | Accent left-rule callout |
| `\| col1 \| col2 \|` | Navy-header table with auto-proportioned column widths. Column alignment from the separator row (v0.9.6): `\|---\|`/`\|:---\|` left, `\|---:\|` right (numbers), `\|:---:\|` centre; header and body cells follow it |
| `- [ ] item` / `- [x] item` | Two-column checklist grid |
| `- item` / `1. item` | Bullet / numbered list. Long items wrap with a hanging indent (v0.9.7): every wrapped line starts at the item's first character; numbers are right-aligned so `9.` and `10.` items start their text at one x; 2-space indents nest (1.5 em per level) and numbers restart at 1 on each deeper level. Same on A4, landscape, 16:9 and in `columns` cells |
| ```` ```diagram <variant> label=85% ```` | Text scale for one diagram (v0.9.7): multiplies the layout's diagram text size; 70–100%, native and SVG; boxes re-measured; nothing below 4.0pt (70% is always usable at body-size text since v0.9.9; an overflow fit (v0.9.10) multiplies the label scale under the same floor, the error names the lowest value); native character limits grow as 1/scale, counts stay. The scale multiplies the body/small ladder of every layout (node title = body: A4 8.9, 16:9 10.5; subtitle and edge label = small: 7.6 / 9pt, v0.9.9); text is not enlarged in cells. See diagram-grammar rules 5–6 |
| ```` ```diagram architecture group=arch-flow ```` / `scale=fixed` | One scale for several diagrams (v0.9.8, architecture/schema): diagrams with the same key are drawn at the smallest height-fit scale any of them needs, so slides with the same structure and different row counts share text size and node widths; fewer rows leave space below instead of wider gaps. `scale=fixed` = one group for the whole deck. Not below 4.0pt (error names the group). See diagram-grammar rule 8 |
| ```` ```diagram architecture fill=height ```` / `fill=off` | Fill the slide height (v0.9.11, 16:9; architecture, schema, process, matrix, tree): a figure shorter than the slide body or its cell grows its row gaps, node / row height (≤1.6x), lane padding or tree gaps until its frame reaches the bottom; text size unchanged, `group=` members keep the group scale. Default from the layout TTL `rd:diagramFillHeight` (slide.ttl: off); A4 ignores it with a warning. See diagram-grammar rule 9 |
| ```` ```diagram tree wrap=on ```` | Two-row tree (v0.9.8, tree only): second-level nodes over the row limit for the cell width go into two rows (6 in a half 16:9 cell → 3 + 3), up to 16; a tree that fits one row is unchanged. See diagram-grammar §10 |
| `- 이름 {page=12}` | Leader line for a table of contents or list of figures (v0.9.6): `이름 ······ 12`, page flush right, dotted leader between. A list with any `{page=…}` item drops its bullets; 2-space indents nest (≤3 levels); items without `{page=…}` print as plain lines. The value is any short text (`12`, `A-1`, `iv`, ≤16 chars) and must end the line. A long name wraps and the leader and number go on its last line. Works in A4, landscape, 16:9 and inside `columns 2/3` cells. The explicit `{page=…}` mark is used instead of a trailing `\| 12` because list items and diagram rows already use `\|` as a separator |
| ```` ```metrics ```` | 2–3 column KPI / risk metric row (`label \| value \| caption`) |
| ```` ```diagram <variant> ```` | Native vector diagram (`steps`, `boundary`, `pipeline`, `layers`, `cycle`; extended: `timeline`, `gantt`, `quadrant`, `compare`, `tree`, `funnel`, `pyramid`, `venn`; maps: `architecture`, `schema`, `process`, `matrix`; charts: `bar`, `dot`, `line` — see §5) |
| ```` ```columns 2 ```` / ```` ```columns 3 ```` / ```` ```columns 4 ```` | 2- to 4-column layout separated by `\|\|\|` (mix prose, lists, callouts, images, or diagrams). The number of cells must equal the count, and only 2-4 are allowed: anything else stops the render (v0.9.11; before, `columns 4` printed as code and extra cells were dropped). Options after the count: a grid ratio `4/6` or `2:3`, and `bare` — see "Columns on the layout grid" below |
| ```` ```grid 2x2 ```` | 4-split boxed 2×2 card grid separated by `\|\|\|` |
| `![caption](path/to/image.png)` | Embedded PNG/JPG image (for charts with no native block, such as radar, line or treemap exports) |
| `<!-- dds {"semantic": ["Decision"]} -->` | Auto-promotes following paragraph (`Decision` → decision badge, `Assumption`/`Claim` → hypothesis, `Policy`/`Constraint`/`Risk`/`Rationale` → callout) |

### Footnotes `[^label]`

- A marker whose label has a definition anywhere in the document (including a `columns`/`grid` cell) is drawn as a superscript of the label **as written** (no renumbering). Works on A4, landscape, academic and 16:9, in paragraphs, headings, the title, table cells, lists, checklists, quotes/callouts and `columns` cells.
- `[^label]: text` (indented at most 3 spaces) is a definition. Definitions stay **where they are written**, one item each, in small text; there is no bottom-of-page placement. Indented lines directly under a definition (2 spaces or a tab) join it; a blank line, a code fence or `$$` ends it.
- Code fences, inline code and formulas are left as typed. A marker without a definition stays literal; a definition with no rendered marker, or a label defined twice, is still listed. Each case prints one `footnotes:` warning and the render continues.
- Not supported: text inside `diagram` blocks (stays literal without a warning, and a marker used only there counts as not rendered; the exceptions are a diagram's `title:` line and an SVG diagram's `caption:`, which are ordinary paragraphs); definitions inside a quote or callout (printed as typed); multi-paragraph definitions. In a long paragraph a superscript can wrap to the start of the next line.

## 5. Extended native diagrams

Same block form as the base five: ```` ```diagram <variant> ````, optional `eyebrow:` / `title:` / `caption:` lines, then `- a | b | c` items. A trailing ` *` marks a focal accent (at most 2 per diagram). Every limit below is checked before rendering; an over-limit block stops the render with a path such as `diagram(gantt).tasks[0]: span 2-4 must satisfy ...`. Limits are A4 (`--layout document`) / 16:9 (`--layout slide`); `--layout landscape` uses the A4 values except the width-bound counts listed in the landscape table below.

| Variant | Syntax | Count limits (A4 / 16:9) |
|---|---|---|
| `timeline` | `- 날짜 \| 제목 \| 설명(선택) *` | 3–6 / 3–5 milestones |
| `gantt` | `columns: 1주 \| 2주 \| …` then `- 작업 \| 2-4` (1-based inclusive column range, or one column `3`) | 2–12 / 2–10 columns, 2–8 / 2–5 tasks |
| `quadrant` | `x: 낮음 \| 높음`, `y: 낮음 \| 높음`, optional `quadrants: 좌상 \| 우상 \| 좌하 \| 우하`, then `- 항목 \| tl` (`tl`/`tr`/`bl`/`br`) | 4 / 2 items per quadrant |
| `compare` | `criteria: 비용 \| 속도 \| …` then `- 대안 \| 값 \| 값 \| …` (one value per criterion) | 2–4 options, 2–6 / 2–4 criteria |
| `tree` | Nested `- 제목 \| 설명(선택)` lines, indented by 2 spaces per level; exactly one unindented root | 3 levels; 2–8 children under the root by cell width (5 in any cell, 8 at full 16:9 width, 6 at A4 width; v0.9.8, table in diagram-grammar §10), up to 3 under each child; `wrap=on` puts an overflowing row into two rows; on 16:9 third-level nodes take a title only |
| `funnel` | `- 단계` / `- 단계 \| 설명` / `- 단계 \| 값 \| 설명` (top = widest) | 3–6 / 3–4 levels |
| `pyramid` | Same as funnel; first line is the top (narrowest) level | 3–6 levels on A4 and 16:9 (v0.9.8): a 6-level pyramid fits a full 16:9 slide or a half cell unscaled; the top band is 30% of the shape at any count, so its title must fit there (a 9-character title needs the full width) |
| `venn` | `- 집합 \| 설명(선택)` per set, optional `center: 교집합 라벨` | 2–3 sets |
| `architecture` | `- 제목 \| 설명 \| 열,행` nodes, `- group 라벨 \| 2-3` zones, `- A > B \| 라벨` edges (`*` accent, `~dashed`, `\n` line break, max 2 lines); node suffix `~Name` colours by meaning (built-in concepts, a project concepts TTL via frontmatter `concepts:` / `--concepts`, or a `kinds: a=라벨 @blue :CUS` line with an optional 1–4 character chip, ≤6 kinds) with an automatic legend; `kind-style: full\|chip\|band` chooses fill colour, chip or left band; see diagram-grammar "Colour by meaning" | ≤4 columns |
| `process` | `lanes: 코드=이름 \| …`, `steps: 단계 \| 단계* \| …`, `data: 코드=이름 \| …`, nodes `- 레인 \| 단계 \| 제목 \| 설명 \| 도구 \| in:코드 out:코드 *`, arrows `- 레인,단계 > 레인,단계 \| normal·focal·trigger`; `~Name` kinds as in `architecture`; `lanes: 코드=이름 @색` colours the lane chip (`@name`, `@#hex`, `~Concept`); `kind-style: full\|chip\|band` as in `architecture` | A4 2–5 lanes × 3–6 steps; landscape 2–4 × 3–8; 16:9 2–3 × 3–8 |
| `matrix` | `cols: 상태 \| …`, `values: 코드=라벨 @색 \| …`, rows `row: 코드 \| 이름 \| dotted.identifier` (or `rows: 코드=이름 \| …`), cells `- 행코드 \| 열번호 \| 값코드, 값코드 \| 참조`; 0–3 chips per cell, empty cells left out, legend automatic | A4 2–16 rows × 2–4 columns; landscape 2–12 × 2–6; 16:9 2–8 × 2–5 |
| `schema` | `- table 이름 \| 표지 \| 열,행`, indented `- 필드 \| 칩 \| 값` rows and `- + 꼬리말`, `- A > B \| 라벨` edges, `frame:`, `legend:` | ≤3 columns |
| `bar` | `- 항목 \| 값` (음수가 있으면 양방향), or `series: A \| B` + `- 항목 \| a \| b` (stacked), optional `unit:`, `decimals:`, `total: 순증감` | 2–12 / 2–7 rows, 2–3 series |
| `flow` | `- source \| 이름 \| 값 [\| 남은 값]`, `- stage \| 이름 \| 값`, `- drop \| 이름 \| 값`, optional `total:` (v0.12.0) | 1–6 / 1–5 sources, 1–4 stages |
| `dotgrid` | `- 이름 \| 값`, optional `shape: ring`, `per: 10` (v0.12.0) | 2–5 parts |
| `share` | `- 이름 \| 값` (v0.12.0) | 2–5 parts |
| `upset` | `sets: A \| B`, `- A + B \| 값`, optional `other: 그 밖 \| 값`, `totals:` (v0.12.0) | 2–6 / 2–5 sets, 2–10 / 2–8 rows |
| `dot` | `series: 2023 \| 2024 \| 2025` + `- 항목 \| v1 \| v2 \| v3` | 2–12 / 2–7 rows, 2–4 series |
| `line` | `- x \| 값` (one line), or `series: A \| B` + `- x \| a \| b`, optional `unit:`, `decimals:`, `height: 70%` (plot height, 40–100%), ` *` on one x; one series also takes `labels: all`, `value_title:`, `change:`, trailing ` ~dashed` (v0.11.0) | 3–16 / 3–10 points, 1–4 / 1–3 series |

Landscape A4 (`--layout landscape`) is about 1.5× the text width of portrait but a shorter page, so only counts that run along the width are relaxed; counts that stack vertically (tasks, rows, tree children, lanes of other diagrams) and all text lengths stay as in portrait:

| Variant | A4 portrait | A4 landscape | 16:9 |
|---|---|---|---|
| `steps` | 2–5 nodes | 2–7 | 2–4 |
| `pipeline` | 3–6 stages | 3–8 | 3–5 |
| `timeline` | 3–6 milestones | 3–8 | 3–5 |
| `gantt` | 2–12 columns | 2–16 | 2–10 |
| `line` | 3–16 points | 3–24 | 3–10 |
| `process` | 2–5 lanes × 3–6 steps | 2–4 lanes × 3–10 steps | 2–4 × 3–8 (4 lanes since v0.9.2) |
| `matrix` | 2–16 rows × 2–4 columns | 2–12 rows × 2–6 columns | 2–10 × 2–6 (v0.9.2); drawn up to 340pt tall (v0.9.3); a cell's reference text goes under the chips when it would sit closer than 1.2 em to the last chip (v0.9.4) |
| `tree` | 2–6 children at full width (5 in any cell) | 2–8 at full width (v0.9.8, by width) | 2–8 at full width |
| others (`boundary`, `layers`, `cycle`, `quadrant`, `compare`, `funnel`, `pyramid`, `venn`, `bar`, `dot`, `architecture`, `schema`) | same as portrait | same as portrait | — |

In document layouts a heading, the single description paragraph directly under it and the following figure (diagram, chart, image, table) stay together: when the figure moves to the next page they move with it. The group is glued only while it is at most 88% of a page tall (`GLUE_FILL_LIMIT` in `render_md.py`); a taller figure or table keeps the older behaviour (only the heading stays with the next block), which avoids blank or half-empty pages. Slides are unchanged.

Text limits (characters, A4 / 16:9): timeline date 20/16, title 28/24, body 80/56 · gantt column label 8/6, task label 28/20 · quadrant item 24/16, x-axis label 16/14, y-axis label 10/8, quadrant name 20/14 · compare option 24/20, criterion 16/14, value 48/28 · tree title 24/16, body 40/24 · funnel/pyramid title 12/10, value 8/8, body 72/40 · venn set 10/8, body 72/48, center 10/8 · bar/dot row label 24/16, series name 12/10, unit 6 · line x label 10/8. Values must be numbers (`1,240`, `−4.56`, `+0.3`); a row label over 2 lines or labels that leave the bars less than 35% of the width stop the render. The 16:9 limits keep a diagram, its headline and a one-line lead on one slide. Besides the character limits, text that still does not fit its shape after wrapping (a gantt column label over 2 lines, a funnel/pyramid band over 2 title lines, a venn label outside its circle or overlap) stops the render with the same kind of path.

Layout notes: funnel/pyramid descriptions sit in a right-hand column with leader lines; venn descriptions form a legend below the circles on A4 and a right-hand column on 16:9. On slides, a diagram that is shorter than the slide grows (gantt/compare/bar/dot rows, line plot height, funnel/pyramid bands, quadrant cells, venn radius) and the rest of the space centers it. Write content to the 16:9 limits when the same file is rendered in both layouts. `architecture`, `schema`, `process` and `matrix` are drawn as SVG in points at the text width (node titles at body size, labels at small size) and embedded as vector; see [diagram-grammar.md §16–19](diagram-grammar.md). Examples: `examples/sample-diagrams-extended.md`, `examples/sample-charts.md` (bar · dot · line), `examples/sample-architecture-schema.md`, `examples/sample-process.md`, `examples/sample-concepts.md` (+ `sample-concepts.ttl`).

## Columns on the layout grid (16:9, v0.9.2)

`columns 2` / `columns 3` / `columns 4` keep equal widths when you give no ratio (unchanged). A ratio snaps the cells to the slide's **editorial column grid**:

- **Grid values** live in the layout TTL (`assets/layout/slide.ttl`), all optional with these defaults: `rd:gridReferenceWidthPx 1920`, `rd:gridMarginPx 96`, `rd:gridColumns 10`, `rd:gridGapPx 32` → 1920 − 2×96 = 1728px = 10 columns × 144px + 9 gaps × 32px. The grid spans the slide's content width, so the px values scale to the page; the page margins (`rd:marginLeftMm` …) are unchanged. A custom layout (`--layout my-slide.ttl`) can change them; a layout without these properties uses the defaults.
- **`columns 2 4/6`** — grid columns per cell: 4 columns (672px) + one gap (32px) + 6 columns (1024px). Other splits: `5/5`, `3/7`. The numbers must be whole, ≥ 1, and add up to at most the grid's column count (fewer leaves the right-hand columns empty); more is an error. `columns 3 3/4/3` for three cells, `columns 4 2/2/3/3` or `1:1:1:2` for four.
- **`columns 2 2:3`** (or `40:60`, `35:65`) — a ratio, scaled to the whole grid and snapped to the nearest whole columns (largest remainder; ties go to the earlier cell): `2:3` → `4/6`, `1:1` → `5/5`, `3:7` → `3/7`. A cell that would get 0 columns (`1:30`) is an error.
- **`bare`** — removes the **column card** (the cell's border and background) of cells that hold a diagram or an image; text cells keep theirs. `bare=all` removes the card of every cell; `bare=1`, `bare=2`, `bare=1,2` pick cells by number. Without `bare` nothing changes. **The diagram keeps its own frame** (grey rounded panel, border, top label) exactly as on A4 (v0.9.3; v0.9.2 removed it too).
- **`frame=none`** — a separate option that also drops the figure's own frame (panel, border) for diagrams in the cells that are affected by `bare`/the ratio; default is `frame=keep`. `columns 2 4/6 bare=all frame=none` = no card and no frame. Figures without a card are centred in their cell.
- **Height fit** (when a ratio or `bare` is given): a figure in a cell fits the slide body height without being cropped or leaving its cell, and its text is never enlarged (v0.9.7; until v0.9.6 SVG figures were laid out narrower and scaled up to 1.5x, so their text grew). Native diagrams grow their cards and spacing. `architecture` and `schema` widen their row gaps (each at most doubled; the rest stays below, top-aligned). A `process` fits by its lane padding (4–36pt per lane); an SVG figure that must still shrink is laid out wider so it spans the full cell width, and a slide process is laid out again at a computed smaller text (v0.9.10 overflow fit) below 85%. The height used for the fit includes the figure's frame, so a framed figure never leaves its cell. The matrix full-size height guard follows the cell height.
- Put the whole block in a four-backtick fence so the diagram fence can nest:

`````markdown
````columns 2 4/6 bare=all
- 왼쪽 설명 불릿
- 둘째 불릿
|||
```diagram tree
...
```
````
`````

**Four cells (v0.9.11).** `columns 4` uses the same widths, gaps, options and height equalizing as 2 and 3. A cell is about 192pt wide on 16:9 and 113pt on A4, and a figure in it shrinks by the ratio fit down to the 4pt text floor; past that the render stops and names the cell width (`does not fit its 192pt …`, `Use a wider cell`). On 16:9, `bar`, `gantt`, `timeline`, `cycle`, `layers`, `quadrant`, `compare` and short-label `line`/`dot` read well; `steps`, `tree`, `pipeline` and `boundary` reach the floor; `architecture`, `schema`, `process`, `matrix`, `venn`, `funnel` and `pyramid` need a wider cell. On A4 keep four cells to text cards and small charts (`gantt`, `timeline`, `cycle`, `layers`, short `bar`), and put four figures side by side on 16:9, or use `columns 2` twice. Example: `examples/sample-columns4.md`.

A five-branch `tree` with three children each wants the right cell at 6 columns or more (`4/6`, `3/7`); at `5/5` labels wrap inside their boxes and the slide is scaled down.


## Display math `$$ ... $$` (v0.10.0)

A line that is only `$$` opens a formula; the next line that is only `$$` closes it (A4 `document` and `landscape`; slides reject it). Multi-line sources are joined with a space and handed to MathText as is, so `|x|`, `x_i`, `\%` never meet the table or inline-emphasis parser. Supported: `+ - =`, `\times \div`, `\frac`, `_`/`^`, `\sum \prod`, `\alpha \sigma \mu \in \geq \leq`, `\mathrm{}`, `\text{}` (Hangul allowed inside both, v0.11.0), `\log \exp`, `\left|x\right|`, `\qquad`, `\%`. Unsupported: inline `$...$` (kept as text), one-line `$$x$$` (error), `\[...\]`, `align`, `\\`, `&`, numbering/references, non-ASCII (Hangul) outside `\text{}`/`\mathrm{}`, formulas in `columns`/`grid` cells. Errors name `file:line` of the opening `$$`. Tokens: `rd:mathFontSize` (8–72, default = body size since v0.11.0), `rd:mathSpaceBefore`/`rd:mathSpaceAfter` (0–72, default 10) in the layout TTL. See SKILL.md "Display math".

## Academic two-column `--layout academic` (v0.10.0)

Title block and overview (`## 개요` / `## Overview`, or the paragraphs before the first heading) span the full width; everything after is one continuous two-column flow (left → right → next page). No mid-body full-width band: `<!-- flow: … -->` markers are ignored with a diagnostic, `<!-- pagebreak -->` is ignored unless `rd:honorExplicitPageBreaks true`. Formulas, short tables (≤5 rows) and figures stay whole; long tables split by row with a repeated header; an over-wide formula is an error (split it by hand). Only the last page's columns are balanced. Tokens and limits: SKILL.md "Academic two-column layout".

