# Markdown Authoring & TTL Skin Guide

`scripts/render_md.py` turns any Markdown (`.md`) file — including Obsidian notes and DDS-rendered Markdown containing `<!-- dds {...} -->` annotations — into an A4 PDF or 16:9 slide deck using a Turtle (`.ttl`) skin.

## 1. Document metadata (optional frontmatter)

```markdown
---
eyebrow: DOCUMENT EYEBROW
title: 문서 제목
subtitle: 부제목
footer_left: 좌측 푸터 라벨
footer_right: 2099.12.31
---
```

If frontmatter is omitted, the first `# H1` becomes the document title.

## 2. Markdown syntax mapping

| Markdown syntax | Rendered visual |
|---|---|
| `# Title` | H1 document/slide title |
| `## EYEBROW :: 제목` or `<!-- eyebrow: ... -->` + `## 제목` | Accent eyebrow + H2 navy heading |
| `### 소제목` | H3 subsection heading |
| `---` | Explicit page break (A4) or slide break (16:9) |
| `> [!decision] 제목` | Dark-navy left badge box |
| `> [!hypothesis] 제목` | Accent-bordered tinted proposition box |
| `> [!important\|note\|tip] 제목` or `> ...` | Accent left-rule callout |
| `\| col1 \| col2 \|` | Navy-header table with auto-proportioned column widths |
| `- [ ] item` / `- [x] item` | Two-column checklist grid |
| `- item` / `1. item` | Bullet / numbered list |
| ```` ```metrics ```` | 2–3 column KPI / risk metric row (`label \| value \| caption`) |
| ```` ```diagram <variant> ```` | Native vector diagram (`steps`, `boundary`, `pipeline`, `layers`, `cycle`) |
| `<!-- dds {"semantic": ["Decision"]} -->` | Auto-promotes following paragraph (`Decision` → decision badge, `Assumption`/`Claim` → hypothesis, `Policy`/`Constraint`/`Risk`/`Rationale` → callout) |

## 3. Fenced diagram DSL

Mark focal highlight nodes with trailing ` *` (at most **2** per diagram). Mark muted containers with `~muted` and hairline-divided boundary zones with `~divided`.

- **`steps`**: `- EYEBROW | Title | Footer | Caption` (or 3 fields `EYEBROW | Title | Body`, or `items: A ; B ; C`), optional `foundation: Title | Body`
- **`boundary`**: `[Zone Title *]` / `[Zone ~muted]` / `[Zone ~divided]` followed by `- Item Title | Body`
- **`pipeline`**: `- 01 Eyebrow | stage-name | output-slot *`
- **`layers`**: optional `direction: down|up`, followed by `- LABEL | Title | Body` or `items: A ; B ; C`
- **`cycle`**: optional `center: Center Label`, followed by 3 or 4 `- 01 | Title | Body` lines

## 4. Customizing TTL skins (`assets/skins/*.ttl`)

Skins live in RDF Turtle (`.ttl`):
- `assets/skins/editorial.ttl` — default editorial skin (navy `#17365D`, burnt tangerine `#BF4520`, paper `#F5F5F5`, ink `#2D3142`)
- `assets/skins/corporate.ttl` — corporate navy/cobalt skin

`scripts/ttl_skin.py` validates WCAG contrast ratios (`primary`, `accent`, `text` against `white`; `diagramInk`, `diagramAccent`, `diagramMuted`, `diagramSoft` against `diagramPaper`) and typography hierarchy (`title > section > subsection > body > small`) before rendering.
