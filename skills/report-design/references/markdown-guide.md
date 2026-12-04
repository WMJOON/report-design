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
| `> [!decision] 제목` | Dark-navy left badge box |
| `> [!hypothesis] 제목` | Accent-bordered tinted proposition box |
| `> [!important\|note\|tip] 제목` or `> ...` | Accent left-rule callout |
| `\| col1 \| col2 \|` | Navy-header table with auto-proportioned column widths |
| `- [ ] item` / `- [x] item` | Two-column checklist grid |
| `- item` / `1. item` | Bullet / numbered list |
| ```` ```metrics ```` | 2–3 column KPI / risk metric row (`label \| value \| caption`) |
| ```` ```diagram <variant> ```` | Native vector diagram (`steps`, `boundary`, `pipeline`, `layers`, `cycle`) |
| ```` ```columns 2 ```` / ```` ```columns 3 ```` | 2-column or 3-column layout separated by `\|\|\|` (mix prose, lists, callouts, images, or diagrams) |
| ```` ```grid 2x2 ```` | 4-split boxed 2×2 card grid separated by `\|\|\|` |
| `![caption](path/to/image.png)` | Embedded PNG/JPG image (ideal for `diagram-design` Quadrant/Radar/Gantt/Treemap exports) |
| `<!-- dds {"semantic": ["Decision"]} -->` | Auto-promotes following paragraph (`Decision` → decision badge, `Assumption`/`Claim` → hypothesis, `Policy`/`Constraint`/`Risk`/`Rationale` → callout) |
