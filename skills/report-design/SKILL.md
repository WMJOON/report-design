---
name: report-design
description: Transform Markdown (.md) files — including DDS-rendered Markdown with semantic annotations or Obsidian notes — into polished Korean A4 editorial documents and 16:9 presentation slides (with 1920x1080 PNG export) using orthogonal Turtle (.ttl) layout and theme files plus native diagram-design style vector diagrams (steps, boundary, pipeline, layers, cycle, timeline, gantt, quadrant, compare, tree, funnel, pyramid, venn, architecture, schema, process, matrix) and native bar/dot/line and survey charts (flow, dotgrid, share, upset, with an evidence strip) in theme colors. Use when converting a Markdown document into a structured A4 report/coursebook with hierarchical headings or a 16:9 slide deck with per-slide headlines and vector diagrams, or customizing color/font themes in TTL.
---

# Report Design (`report-design`)

## Goal

Take a Markdown (`.md`) file as the source of truth — whether a plain Obsidian note or Markdown rendered by `document-design-system` (DDS) — enrich key structural flows with `diagram-design` style vector diagrams, and render a publication-grade Korean A4 document or 16:9 slide deck governed by separated **`layout/*.ttl`** (fixed geometry & typography) and **`theme/*.ttl`** (font-family & colors only).

## Architecture (`{layout, theme}.ttl`)

- **`assets/layout/document.ttl` (fixed)**: A4 portrait geometry + **hierarchical heading typography** (`H1 20.5pt > H2 13.5pt > H3 10.5pt > H4 9.5pt > Body 8.9pt > Small 7.6pt`). Enforces at most one `H1` and no skipped heading levels (`H1 → H3` or `H2 → H4` rejected).
- **`assets/layout/document-landscape.ttl` (fixed)**: same as `document.ttl` on A4 landscape, for wide tables. Use `--layout landscape` (or `document-landscape`); width-bound diagram counts are relaxed there (`steps` ≤7, `pipeline`/`timeline` ≤8, `gantt` ≤16, `line` ≤24, `process` 3–10 steps × 2–4 lanes, connectors routed around cards with 3pt clearance when it costs ≤1.15× the 1.5pt route; `matrix` 2–12 rows × 2–6 columns — see markdown-guide §5). In documents a heading + its one description paragraph stay on the same page as the figure that follows.
- **`assets/layout/slide.ttl` (fixed)**: 16:9 widescreen geometry + **per-slide headline typography** (`Cover 28pt`, `SlideHeadline 20.5pt`, `Subhead 12.5pt`, `Lead 12pt` (first paragraph under a headline), `Body 10.5pt`, `Small 9pt`). Enforces **exactly one top headline (`#` or `##`) on every slide** separated by `---`.
- **`assets/theme/{editorial,corporate}.ttl` (customisable)**: Declares **only** `rd:fontFamily`, document colors, diagram colors, and `rd:defaultFooterRight`. Themes cannot override typography or layout; `scripts/ttl_loader.py` enforces WCAG contrast ratios and rejects typography declarations inside theme files.

## Primary workflow (Markdown → `{layout, theme}.ttl` → PDF / 16:9 Slides)

1. **Read the source `.md`**: Understand narrative flow, tables, decisions, callouts, and where a visual diagram communicates structure better than prose.
2. **Prepare the render-ready `.md`** (into a working copy unless asked to edit the original in place):
   - **Document mode (`--layout document`)**: Maintain strict heading hierarchy (`#` once or frontmatter `title`, then `##` → `###` → `####`). `#####`/`######` render as H4. In table cells, `<br>` (also `<br/>`, `<br />`) breaks the line.
   - **Slide mode (`--layout slide`)**: Separate slides with `---`. Give **every slide** one crisp `#` or `##` headline (optionally `EYEBROW :: 슬라이드 헤드라인`), use `###` only for secondary subheads, and keep **one diagram per slide**.
   - Insert concise ```` ```diagram <variant> ```` (`steps`, `boundary`, `pipeline`, `layers`, `cycle`) and ```` ```metrics ```` blocks only where visual topology beats prose. Reserve focal accent (`*`) for **at most 1–2 nodes per diagram**. Node cards are flat (no drop shadow) by default; ```` ```diagram <variant> shadow=on ```` restores the faint shadow for one native diagram. See [references/markdown-guide.md](references/markdown-guide.md) and [references/diagram-grammar.md](references/diagram-grammar.md).
   - Extended native variants (same block form, A4 and 16:9): `timeline` (milestones), `gantt` (task bars over column ticks), `quadrant` (2×2 with axis labels), `compare` (2–4 options × criteria cards), `tree` (org chart, 3 levels, 5–8 children by cell width, `wrap=on` for two rows), `funnel`, `pyramid`, `venn` (2–3 sets), `architecture` (current-state system map: zones, grid nodes, labeled orthogonal connectors, node kinds `~Name` coloured by meaning with a legend: built-in concepts, a project concepts TTL via frontmatter `concepts:` or `--concepts`, or a `kinds:` line such as `customer=고객 @blue :CUS` (`:CUS` = 1–4 char chip, `@#hex` keeps its hue); `kind-style: full|chip|band` picks fill colour, top chip or left band; `scripts/init_concepts.py` starts a concepts file), `schema` (DB/ontology tables with field chips and relations), `process` (lane × step grid, 16:9 up to 4 lanes; `lanes: A=이름 @색` colours the lane chips, `kind-style: full|chip|band` like architecture, descriptions wrap to 2 lines: who does what, IN/OUT data chips, tools), `matrix` (item rows × state columns, 16:9 up to 10 × 6, reference text never crowds the chips, 0–3 value chips per cell coloured by `values: 코드=라벨 @색`, dotted row identifiers, optional cell references, automatic legend), and charts `bar` (simple, diverging when values are negative, stacked with `series:` and optional `total:` net dot) `dot` (one value per row at 2–4 points in time) and `line` (1–4 series over 3–16 ordered x values, e.g. quarters). For a one-series monthly trend, `line` also takes `labels: all` (value at every point), `value_title:`, `change: 제목` (period-over-period % bars below, computed from the values) and ` ~dashed` on trailing provisional points (v0.11.0). **Survey charts (v0.12.0)**: `flow` (sources → stages with what each stage removed), `dotgrid` (one dot = one item, `shape: grid|ring`), `share` (one 100% bar), `upset` (overlaps between 2–6 sets); totals that do not add up stop the render. **Evidence strip (v0.12.0)**: `basis:`, `asof:`, `source:`, `check: direct|original|reported|unverified`, `note:` print 모수·시점·출처·확인·주의 under any extended native chart; set `check` to what was really verified (diagram-grammar §15d–15e, `examples/sample-survey.md`). Use `bar`/`dot`/`line` instead of matplotlib or SVG images so charts share the theme colors and fonts. Syntax and limits: [references/markdown-guide.md §5](references/markdown-guide.md); over-limit items or overflowing text stop the render with the offending path.
3. **Render with `scripts/render_md.py`**:
   - **Python environment**: if `.venv/bin/python` exists in this skill folder, run the script with it (`.venv/bin/python scripts/render_md.py ...`). Otherwise use the `uv run --with ...` form below. To create the venv once: `bash scripts/setup_venv.sh` (Python 3.10+, installs `requirements.txt`; `--force` rebuilds).
   ```bash
   # A4 Document PDF (default: --layout document --theme editorial)
   uv run --with reportlab --with pypdf --with rdflib python3 scripts/render_md.py \
     --input /absolute/path/doc.md \
     --layout document \
     --theme editorial \
     --output /absolute/path/output.pdf

   # 16:9 Slide Deck PDF + exact 1920x1080 Full HD PNG slides
   uv run --with reportlab --with pypdf --with rdflib python3 scripts/render_md.py \
     --input /absolute/path/slides.md \
     --layout slide \
     --theme editorial \
     --output /absolute/path/slides.pdf \
     --export-png-dir /absolute/path/slides-png \
     --png-dpi 144
   ```
   **Fill the height** (v0.9.11, 16:9): ```` ```diagram architecture fill=height ```` (architecture, schema, process, matrix, tree) grows row gaps, node / row height (≤1.6x) and lane padding, then centres the rest, so the frame reaches the bottom of the slide body or cell at the same text size (group members keep the group scale). Layout default `rd:diagramFillHeight` (slide.ttl: off), `fill=off` per fence; A4 ignores it with a warning (diagram-grammar rule 9).
   **One scale per group** (v0.9.8): ```` ```diagram architecture group=<key> ```` (or `scale=fixed` for the whole deck; architecture/schema only) draws same-key diagrams at the smallest height-fit scale among them, so consecutive slides keep one text size; never below 4.0pt (diagram-grammar rule 8).
   **Diagram label scale** (v0.9.7): ```` ```diagram <variant> label=85% ```` shrinks one diagram's text (70–100%, native and SVG, never below 4.0pt; since v0.9.9 every diagram allows 70%; an overflow fit multiplies it, same floor); boxes and wraps are recomputed and native character limits grow as 1/scale.
   **Diagram text = layout body** (v0.9.9, every layout; 16:9 since v0.9.7): every diagram text is one of three steps (v0.9.11): title = layout body (A4 8.9pt, 16:9 10.5pt; node titles and zone/group/lane titles, the latter Semibold muted against Bold ink), sub = small (7.6 / 9pt; subtitles, edge labels, values), meta = small×8/9 (6.76 / 8pt; eyebrows, chips, legends, captions, axis ticks), native and SVG alike, process and matrix included (a process card title and matrix row/column heads are titles). Largest sizes: figures shrink only when they overflow, never grow. An SVG figure that overflows a limit (height, line count, box width) is laid out again at a computed scale (available / needed, re-measured, ≤3 re-layouts, no search; v0.9.10), down to 4.0pt text, then an error naming the needed scale; an A4 SVG figure shrinks by the ratio that keeps it with its heading. Figures are never enlarged to fill a cell (text size stays): architecture/schema widen row gaps (≤2x; `fill=height` lifts the cap and fills the slide body / cell, below), a slide process fits by lane padding, as a drawing down to 85%, then by the overflow fit. Native diagrams (v0.9.11) use the same ratio fit: a text over its place is laid out at a computed smaller text, and a diagram that makes its slide (or A4 page) overflow is drawn smaller itself (laid out wider, drawn at available / needed) instead of the whole slide; 4.0pt floor, then an error.
   **List hanging indent** (v0.9.7): wrapped list lines start at the item's first character; numbers right-aligned; 2-space indents nest.
   **Leader lines and column alignment** (v0.9.6): a list item ending in `{page=12}` renders as `이름 ······ 12` (table of contents, list of figures; nested by 2-space indent, works in `columns` cells); table separator `|---:|` right-aligns and `|:---:|` centres a column.
   **Table cell merge** (off by default; `--table-merge auto` turns it on) a blank cell in a table's leading columns merges into the cell above (row span), so rows that continue a group can leave the group column empty. A blank cell merges only when every cell to its left in that row is also blank; a blank in a later column stays its own cell. Long runs are split into equal chunks of at most 6 rows so the table can still break across pages. Leave it off for tables whose first-column blanks mean "no value".
   **Table column alignment** (off by default; `--table-align section` turns it on) similar tables inside one `#`/`##` section share column widths computed from all their rows. Tables are similar when they have the same column count and either the same header labels (ignoring parenthesized codes, spaces, case) or a similar content-length profile (each column's natural width share within 12% of the table width).
   **Table cell padding**: `rd:tableCellPaddingY` in the layout TTL, 2.5pt above and below on A4 since v0.11.0 (5pt before; slides keep 5pt).
   **Table grid** (off by default; `--table-grid 12` turns it on, valid 2..24): after sizing, every table's column lines snap to an N-cell grid across the text width, so tables with different column counts still share vertical lines. Each column keeps at least one cell; tables with more than 12 columns are not snapped.
   **Page breaks**: a line `<!-- pagebreak -->` starts a new page (for example before each chapter), and is skipped when the page is already empty.
   **Parallel edges** (v0.9.12–v0.9.13, architecture/schema): vertical runs that share a column gap and a height are drawn ≥6pt (12px) apart, ordered for the fewest crossings, and each label sits beside its own line (nearer it than any other line), or, for mixed up/down stems with no free side, on its own last horizontal run into the target (v0.9.13); the gap widens when needed (text kept ≥85% of the layout size), a lone vertical line moves within its gap to make room, and a label left on its line is warned (diagram-grammar rule 5).
   **No orphan pages**: in slide mode a body taller than one slide is scaled down to fit (stderr names the slide and scale) instead of spilling onto a new page; when a native diagram is what overflows, only that diagram is drawn smaller (v0.9.11). After rendering, any page with nothing but header/footer stops the render with the page numbers; `--allow-blank-pages` turns the check off. **Section breaks** (document layouts, off by default; the CLI flag overrides frontmatter `section_break`): `fit` keeps each `#`/`##` section on one page when it fits and moves it to a new page only when it would overflow (recommended for reports); `h2` starts every `#`/`##` section after the first on a new page; `h3` also breaks at `###`.
   **Chart and table together**: put the ```` ```diagram bar|dot|line ```` block above the table that holds the same numbers.
   **Images**: `![caption](figure.png)` embeds a raster image scaled to fit. `![caption](figure.svg)` embeds the SVG as vector (read with svglib, same fit box). SVG text takes the theme font: any font name in the SVG (Inter, Pretendard, sans-serif, ...) becomes `DS-Regular`, or `DS-Bold`/`DS-Semibold` when the name or weight asks for bold, so Korean text renders.
   `--layout` and `--theme` accept shorthand names (`document`/`landscape`/`slide`, `editorial`/`corporate`) or explicit `.ttl` paths. Pass `--font-dir /path/to/fonts` when `NotoSansKR-{Regular,SemiBold,Bold}.ttf` are outside `~/Library/Fonts`. Pass `--expect-pages N` to enforce exact page/slide count.
4. **Visual verification (required)**: Convert to PNG (`--export-png-dir` or `pdftoppm -png -r 160`) and inspect every page. Confirm Korean glyphs, Document heading hierarchy or Slide headline prominence, color contrast, table widths, uniform diagram card heights, crisp arrows, and zero clipping.

**Tests** (from the skill folder): `.venv/bin/python -m pytest` runs every `tests/test_*.py` as one item in its own process (`tests/conftest.py`); a single file also runs directly with `.venv/bin/python tests/test_<name>.py`.

## Display math (`$$` blocks, v0.10.0)

Document and landscape layouts draw display formulas with MathText (matplotlib, `cm` font set, glyphs as outlines) → SVG → svglib → **vector paths** in the PDF. No LaTeX, shell or network. matplotlib is imported only when a document has a formula; install with `bash scripts/setup_venv.sh` (or `pip install 'matplotlib>=3.10.8,<4'`).

**Syntax**: a stand-alone `$$` line opens, the next stand-alone `$$` closes. Lines between are joined with one space; `| _ * \ %` reach MathText untouched (no Markdown/XML pass). Code fences keep their `$$` as code.

```
$$
ECE=\sum_{b=1}^{B}\frac{n_b}{N}\left|acc(b)-conf(b)\right|
$$
```

**Supported** (verified): `+ - =`, `\times \div`, `\frac`, subscripts/superscripts, `\sum \prod`, `\alpha \sigma \mu \in \geq \leq`, `\mathrm{}`, `\text{}`, `\log \exp`, `\left|x\right|`, `\qquad`, `90\%`. Other MathText commands may draw but are not guaranteed.
**Hangul** (v0.11.0): write it inside `\text{...}` or `\mathrm{...}`, e.g. `\text{번레이트}=\frac{\text{필요 인시}}{\text{투입 가능 인시}}`. It is drawn as vector outlines with the report font; variables in that formula use a serif italic (STIX). Formulas without Hangul keep the `cm` font.
**Not supported** (clear error or literal text): inline `$...$` (stays plain text), one-line `$$x$$`, `\[...\]`, `align`/`\begin`/`\\`/`&`, equation numbers and references, Hangul or any non-ASCII outside `\text{}`/`\mathrm{}`, formulas inside `columns`/`grid` cells, slides (`--layout slide` rejects `$$`). Landscape renders but is only smoke-tested.

**Failure handling**: an empty block, a missing closing `$$`, a blank line inside, an unknown macro or a MathText parse error stops the render with `file:line:` of the opening `$$`; no PDF is written and nothing is replaced by an empty image. A formula wider than the frame is shrunk to fit (never enlarged); if that would go below 8pt it stops and asks you to split the formula into two `$$` blocks.

**Layout tokens** (`layout/*.ttl`, points, optional): `rd:mathFontSize` = body size (A4 8.9, Academic 9.5; 8–72; 15 until v0.10.0). Every formula, Latin or Hangul, uses it, with full-size fractions, `rd:mathSpaceBefore` 10 (0–72), `rd:mathSpaceAfter` 10 (0–72). Spacing collapses with the neighbours' (max, not sum) and `spaceBefore` is dropped at the top of a page. Colour = theme `colors.text`.

**Writing order** (P1): concept definition → variable definitions → general formula (display block) → worked example → interpretation. Put formulas under a table instead of inside table cells. Write `pp` (percentage points) and `%` as different units. When the page count is not fixed, use `<!-- pagebreak -->` to keep margins; when it is fixed (`--expect-pages`), do not shrink type or formula spacing to squeeze it in.

## Academic two-column layout (`--layout academic`, v0.10.0)

`assets/layout/academic.ttl` (still `layoutMode document`) sets `rd:bodyColumns 2`. Only the title block and the overview span the full width; the whole body after it is ONE continuous two-column flow (left → right → next page, source order). There is no full-width band inside the body: no `flow: wide`, no auto-wide promotion, no page break on section changes. Branching is on the resolved token `tokens["body"]["columns"]`; layouts without the tokens stay one column.

Overview: the first body heading `## 개요` / `## Overview` (also 초록/요약/Abstract/Summary) up to the next heading of the same or higher level; compatibility path: plain paragraphs before the first heading. No overview → columns start right under the title. A long overview continues full width onto the next pages, then columns start.

Tokens (layout TTL → `tokens["body"]`): `rd:bodyColumns` 1|2, `rd:bodyColumnGap` 18, `rd:bodyColumnMinWidth` 180 (narrower → one column + warning), `rd:overviewFullWidth` true, `rd:overviewBodyGap` 7, `rd:balanceLastColumns` true, `rd:honorExplicitPageBreaks` false, `rd:tableCellPaddingX` 3.5, `rd:tableCellPaddingY` 2.5, `rd:chartLabelScale` 0.88. Academic typography: H2 13.5/18, H3 11.5/15, H4 10/13.5, body 9.5/14, small/table 8.2/11.2; margins L/R 17 mm, top 18, body bottom 26, footer baseline 13.5.

Rules: `<!-- pagebreak -->` is ignored with a diagnostic unless `rd:honorExplicitPageBreaks true`; `<!-- flow: … -->` markers are never executed, only diagnosed. Heading keeps ≥2 lines of what follows; paragraphs keep ≥2 lines on each side of a split. Formulas are never split and are measured at the column width (too wide → error with the location; split the formula by hand). Tables of ≤5 rows (header included) stay whole when they fit; longer tables split at row boundaries with a repeated header and never leave a header-only or header+1-row fragment; column widths come from measured text. Bar/dot charts default to label scale 88% and are re-measured at the column width; diagrams reflow at the column width. Only the LAST page is balanced (bounded candidate search; kept natural if the page count, order or earlier pages would change; the reason is printed). Missing glyphs in the report fonts are reported (advisory; no subset fonts).

Limits: slides ignore the markers and reject math; `--section-break fit` and `group=` are not applied; formulas in `columns`/`grid` cells are unsupported; 3+ columns, floats, bottom-of-page footnote placement (`[^1]` markers and definitions render in place, see markdown-guide), sidebars, auto equation numbers and PDF/UA are out of scope; the CJK paragraph-split spacing fix is academic-only. Fixtures: `examples/sample-academic.md`, `tests/fixtures/academic-layout.md`; `python3 scripts/render_md.py --input examples/sample-academic.md --layout academic --theme editorial --output out.pdf --expect-pages 3`.

## Vector chart in the common panel (`diagram svgchart`, v0.10.0)

An SVG **Plot** (axes, regions, lines, labels; no card/title/caption) goes through the native Diagram panel, so it looks like `bar`/`quadrant`/`cycle`: ```` ```diagram svgchart label=88% ```` with `eyebrow`, `path` (relative to the Markdown file, inside its folder), `theme: inherit|preserve`, `data_kind: conceptual|synthetic|measured` (+ `source`, `source_locator` for measured), `caption`. `inherit` maps `data-rd-role="primary|primary-tint|accent|accent-tint|ink|muted|soft|rule|paper|paper-2|white"` to the theme colours; `preserve` keeps the file's colours. The Plot is scaled to the panel's inner width, stays vector and is never promoted to full width. Unsafe SVG (script, foreignObject, raster image, external references, DOCTYPE/ENTITY, > 512 KB) and paths outside the Markdown folder are errors. Plain `![](x.svg)` is unchanged. Details and limits: `references/diagram-grammar.md` §15c. Example: `examples/sample-chart-panel.md`.

## DDS integration

When the input `.md` was rendered by `document-design-system` (`scripts/render.py`), `render_md.py` parses `<!-- dds {...} -->` annotations silently and promotes semantic blocks automatically:
- `Decision` → dark-navy `decision` badge box
- `Assumption`, `Claim`, `Hypothesis`, `DecisionQuestion` → accented `hypothesis` box
- `Policy`, `Constraint`, `Risk`, `Rationale`, `Critique`, `UnresolvedIssue` → left-accent `callout`

## References & Examples

Load only the reference needed for the current task:
- [assets/ontology/data-visualization.ttl](assets/ontology/data-visualization.ttl) — RDF/OWL catalog mapping 25 visualization types (23 `native`, 2 `diagram-design` template references); with [viz-vocabulary.ttl](assets/ontology/viz-vocabulary.ttl) (`rd:semanticColor`, `rd:dashPattern`, `rd:stripes`), [viz-shapes.ttl](assets/ontology/viz-shapes.ttl) (SHACL) and built-in [viz-concepts.ttl](assets/ontology/viz-concepts.ttl) for `~Customer`-style node kinds (`scripts/init_concepts.py`, `scripts/validate_concepts.py`)
- [examples/sample-math.md](examples/sample-math.md), [examples/sample-math-edge.md](examples/sample-math-edge.md) — display-math samples (fictional values; page-end, over-wide and Hangul-adjacent cases)
- [references/markdown-guide.md](references/markdown-guide.md) — Markdown syntax, `columns 2|3|4` (4 since v0.9.11; slide grid ratios `4/6`·`2:3`, `bare` (column card only), `frame=none`, height-fit figures), `grid 2x2`, image embedding, and `{layout, theme}.ttl` rules
- [references/diagram-grammar.md](references/diagram-grammar.md) — exact DSL syntax for `steps`, `boundary`, `pipeline`, `layers`, `cycle`, `timeline`, `gantt`, `quadrant`, `compare`, `tree`, `funnel`, `pyramid`, `venn`, `architecture`, `schema`, `process`, `matrix`
- [references/diagram-catalog.md](references/diagram-catalog.md) — `diagram-design` selection matrix and 20 copy-paste recipes
- [references/slide-patterns.md](references/slide-patterns.md) — 16:9 slide deck composition archetypes (`--layout slide`)
- [references/theme-customization.md](references/theme-customization.md) — custom `.ttl` color/font theme presets and WCAG rules
- [references/dds-integration.md](references/dds-integration.md) — DDS `<!-- dds {...} -->` semantic promotion & Obsidian syntax mapping

Keep bundled examples (`examples/sample-handbook.md`, `sample-slides.md`, `sample-architecture-rfc.md`, `sample-weekly-brief.md`, `sample-diagrams-extended.md`, `sample-charts.md`) explicitly fictional and free of real client, company, product, project, or strategy content.
