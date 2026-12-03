---
name: reportlab-design-system
description: Create polished Korean A4 documents, editorial coursebooks, handouts, and 16:9 presentation PDFs with a token-driven ReportLab design system and native diagram-design style vector diagrams. Use for flat editorial briefs, lecture coursebooks, executive presentation PDFs, custom font and colour branding, semantic question, agenda, hypothesis, decision, and checklist components, or embedded vector editorial diagrams (steps, boundary, pipeline, layers, cycle) styled after cathrynlavery/diagram-design with strict WCAG contrast and layout validation from YAML content.
---

# ReportLab Design System

## Goal

Render reusable Korean documents with a clear editorial hierarchy across A4 portrait and 16:9 landscape media. Combine flat editorial typography, tables, callouts, and semantic components with native vector diagrams (`steps`, `boundary`, `pipeline`, `layers`, `cycle`) styled after `cathrynlavery/diagram-design` — all driven by validated YAML tokens and content schemas.

## Required workflow

1. Select `layouts/document.yaml` for A4 portrait documents or `layouts/presentation.yaml` for 16:9 landscape presentation PDFs.
2. Pick a token file:
   - `assets/design-tokens.yaml` for the classic navy/blue corporate palette.
   - `assets/design-tokens-editorial.yaml` for the editorial coursebook + `diagram-design` skin (navy `#17365D`, burnt-tangerine `#BF4520` focal accent, `#F5F5F5` paper, `#2D3142` ink, `#4F5D75` muted arrows).
   - Read [references/design-tokens.md](references/design-tokens.md) before editing token values.
3. Read [references/component-contract.md](references/component-contract.md) and, when using diagrams, [references/diagram-grammar.md](references/diagram-grammar.md). Model each page as rows containing one or more components. Use `examples/` as schema fixtures.
4. Use only the supported component types: `title`, `heading`, `text`, `callout`, `metric`, `table`, `list`, `timeline`, `comparison`, `question_grid`, `numbered_items`, `hypothesis`, `decision`, `checklist`, and `diagram`.
5. Render using `scripts/render_design_system.py` (or `uv run --with reportlab --with pypdf python3 scripts/render_design_system.py ...` when ReportLab is not in the default Python runtime).
6. Convert every output page to PNG and visually inspect it. Shorten copy or split pages rather than bypassing validation or shrinking typography below a readable size.

Keep bundled examples explicitly fictional and free of real client, company, product, project, or strategy content. Use them only as schema and layout fixtures.

## Architecture

- `assets/design-tokens.yaml` & `assets/design-tokens-editorial.yaml`: user-customisable `font_family`, `color_palette`, optional `diagram_palette`, media-specific `typography`, and global `spacing`.
- `layouts/*.yaml`: fixed canvas, margins, and page chrome. A4 uses no top header and keeps a footer only; presentation pages retain a compact header/footer. Use optional `document.footer_right` to replace the default right-footer label (e.g., date or blank for page number only).
- content YAML: information, semantic components, and declarative `diagram` specs only.
- `scripts/render_design_system.py` + `scripts/diagram_components.py`: ReportLab renderer and vector diagram engine. Uses macOS Ruby's standard YAML parser so no PyYAML package is required in the PDF runtime.

## Rendering

A4 document PDF:

```bash
uv run --with reportlab --with pypdf python3 scripts/render_design_system.py \
  --tokens assets/design-tokens-editorial.yaml \
  --layout layouts/document.yaml \
  --content /absolute/path/content.yaml \
  --output /absolute/path/output.pdf
```

16:9 slide deck PDF + optional Full HD (`1920×1080`) PNG slides:

```bash
uv run --with reportlab --with pypdf python3 scripts/render_design_system.py \
  --tokens assets/design-tokens-editorial.yaml \
  --layout layouts/presentation.yaml \
  --content /absolute/path/slides.yaml \
  --output /absolute/path/slides.pdf \
  --export-png-dir /absolute/path/slides-png \
  --png-dpi 144
```

- `--expect-pages N`: enforce exact page/slide count.
- `--font-dir /path/to/fonts`: use when `NotoSansKR-{Regular,SemiBold,Bold}.ttf` are outside `~/Library/Fonts`.
- `--export-png-dir <dir>` + `--png-dpi 144`: exports exact `1920×1080` PNG slide images for Keynote, PowerPoint, or Google Slides (`288` for 4K `3840×2160`).

## 16:9 slide mode guidelines

- Keep **one diagram per slide** (optionally paired with one concise `callout` or `decision` takeaway bar underneath). Never stack two diagrams vertically on one 16:9 slide.
- Diagram typography and spacing automatically scale up (`1.35×`) under `layouts/presentation.yaml` for conference-room readability.
- Use `examples/editorial-diagram-presentation.yaml` as the 5-slide schema reference covering all five variants (`steps`, `boundary`, `pipeline`, `layers`, `cycle`).

## Component, diagram, and grid rules

- Build each page with `rows`; each row has `columns` containing components. A row with 2–3 columns must use the **same component `type`** across every column.
- Map Markdown hierarchy explicitly: `title` is `#`; `heading` (`level: 2` or `3`, optional `eyebrow`) is `##` or `###`. Use `title` only once, in the opening row of page 1.
- Full-width-only components: `heading`, `table`, `question_grid`, `numbered_items`, `hypothesis`, `decision`, `checklist`, and `diagram`.
- For `diagram` components (see [references/diagram-grammar.md](references/diagram-grammar.md)):
  - Pick one variant: `steps` (progression + optional checklist card + optional `foundation` bar), `boundary` (zones with nested cards or divided blocks), `pipeline` (compact 3–6 stage I/O flow), `layers` (vertical tier stack), or `cycle` (3–4 node feedback loop).
  - Reserve `accent: true` for **at most 1–2 focal nodes** per diagram (enforced by validator).
  - Keep copy terse (target 4/10 editorial density). If a 3-column table communicates the same thing, use `table` instead.
- Do not bypass component validation to make oversized content fit. Shorten or split the content instead.

## Validation

```bash
pdfinfo /absolute/path/output.pdf
pdftoppm -png -r 160 /absolute/path/output.pdf /absolute/path/tmp/preview
```

Confirm Korean glyphs, title/eyebrow hierarchy, colour contrast, column alignment, diagram arrow/border crispness, uniform card heights, footer placement, and zero text clipping or overlap.
