---
name: reportlab-design-system
description: Transform Markdown (.md) files — including DDS-rendered Markdown with semantic annotations or Obsidian notes — into polished Korean A4 editorial PDFs and 16:9 presentation slides (with 1920x1080 PNG export) using Turtle (.ttl) design skins and native diagram-design style vector diagrams (steps, boundary, pipeline, layers, cycle). Use when converting a Markdown document into an editorial report, coursebook, handout, or 16:9 slide deck with embedded vector diagrams, or customizing ReportLab typography and colour skins in TTL.
---

# ReportLab Design System (`report-design`)

## Goal

Take a Markdown (`.md`) file as the source of truth — whether a plain Obsidian note or Markdown rendered by `document-design-system` (DDS) — enrich key structural flows with `diagram-design` style vector diagrams, and render a publication-grade Korean A4 PDF or 16:9 slide deck governed by a Turtle (`.ttl`) skin.

## Primary workflow (Markdown → TTL Skin → PDF / 16:9 Slides)

1. **Read the source `.md`**: Understand the document's narrative, tables, decisions, callouts, and where a visual diagram communicates structure better than prose.
2. **Enrich with diagrams & layout breaks** (into a render-ready `.md` copy unless the user asks to edit the original in place):
   - Keep prose, tables, lists, checklists, Obsidian callouts (`> [!decision]`, `> [!important]`, `> [!hypothesis]`), and DDS `<!-- dds {...} -->` annotations intact.
   - Insert concise ```` ```diagram <variant> ```` blocks (`steps`, `boundary`, `pipeline`, `layers`, `cycle`) and ```` ```metrics ```` blocks only where visual topology beats text. Read [references/markdown-guide.md](references/markdown-guide.md) and [references/diagram-grammar.md](references/diagram-grammar.md).
   - Reserve focal accent (`*`) for **at most 1–2 nodes per diagram** (validator rejects >2).
   - For 16:9 slides (`--layout slides`), separate slides with `---` and keep **one diagram per slide** (optionally paired with one takeaway callout or decision bar).
3. **Select a Turtle (`.ttl`) skin**:
   - `assets/skins/editorial.ttl` (default): `diagram-design` editorial skin (`#17365D` navy, `#BF4520` burnt-tangerine accent, `#F5F5F5` paper, `#2D3142` ink).
   - `assets/skins/corporate.ttl`: corporate navy/cobalt skin.
   - All skins are validated for WCAG contrast and typography hierarchy by `scripts/ttl_skin.py`.
4. **Render PDF (and optional `1920×1080` PNG slides)**:
   ```bash
   # A4 document PDF
   uv run --with reportlab --with pypdf --with rdflib python3 scripts/render_md.py \
     --input /absolute/path/doc.md \
     --skin assets/skins/editorial.ttl \
     --layout document \
     --output /absolute/path/output.pdf

   # 16:9 slide deck PDF + exact 1920x1080 Full HD PNG slides
   uv run --with reportlab --with pypdf --with rdflib python3 scripts/render_md.py \
     --input /absolute/path/slides.md \
     --skin assets/skins/editorial.ttl \
     --layout slides \
     --output /absolute/path/slides.pdf \
     --export-png-dir /absolute/path/slides-png \
     --png-dpi 144
   ```
   Pass `--font-dir /path/to/fonts` when `NotoSansKR-{Regular,SemiBold,Bold}.ttf` are outside `~/Library/Fonts`. Pass `--expect-pages N` to enforce exact page/slide count.
5. **Visual verification (required)**: Inspect every rendered PNG page (`pdftoppm -png -r 160` or `--export-png-dir`). Confirm Korean glyphs, heading/eyebrow hierarchy, contrast, table widths, uniform diagram card heights, crisp arrows, and zero clipping or page overflow.

## DDS integration

When the input `.md` was produced by `document-design-system` (`scripts/render.py` with annotations), `render_md.py` parses `<!-- dds {...} -->` comments silently (never printing raw HTML comments) and automatically renders semantic components:
- `Decision` → dark-navy `decision` badge box
- `Assumption`, `Claim`, `Hypothesis`, `DecisionQuestion` → accented `hypothesis` box
- `Policy`, `Constraint`, `Risk`, `Rationale`, `Critique`, `UnresolvedIssue` → left-accent `callout`

## Legacy YAML path

The legacy structured YAML renderer (`scripts/render_design_system.py` with `assets/design-tokens*.yaml` and `layouts/*.yaml`) remains available for backward compatibility with existing YAML fixtures; see [references/component-contract.md](references/component-contract.md) and [references/design-tokens.md](references/design-tokens.md). Prefer `render_md.py` + `assets/skins/*.ttl` for all new documents and slides.

Keep bundled examples explicitly fictional and free of real client, company, product, project, or strategy content.
