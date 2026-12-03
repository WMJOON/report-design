# Component contract

The renderer enforces these constraints before creating a PDF.

Component text styles resolve through `typography.document` or `typography.presentation` in [design-tokens.md](design-tokens.md).

## Page and grid

- Use 1–3 components per row.
- When a row has 2–3 columns, every component must use the same `type`. Mixed component types in one row are rejected because their internal geometry creates unstable visual alignment.
- Use at most 10 rows on an A4 document page and 4 rows on a 16:9 presentation page.
- Put `title` only in the first row of the first page and full width. Use it at most once per document or presentation; no page requires a `title`.
- Use `heading` full width with `level: 2` or `3` for section breaks. A continuation page may start with a level-2 `heading` when a section label is useful.
- Put `table`, `question_grid`, `numbered_items`, `hypothesis`, `decision`, `checklist`, and `diagram` in a full-width row. Use at most one generic `table` per page.
- Set `width` only to a positive relative number.

## Components

| Type | Required fields | Limit |
|---|---|---|
| `title` | `title`; optional `eyebrow`, `subtitle` | title 70 chars on A4, 48 on 16:9; eyebrow 72 |
| `heading` | `text`, `level`; optional `eyebrow` | level 2 or 3; full-width row; eyebrow 72 |
| `text` | `title`, `body`; optional `level` | body 800 chars on A4, 260 on 16:9 |
| `callout` | `label`, `body` | same body limits as text |
| `metric` | `label`, `value`, `caption` | value 16 chars, caption 60 |
| `table` | `title`, `columns`, `rows`; optional `level` | 2–4 columns; 8 rows on A4, 6 on 16:9 |
| `list` | `title`, `items`; optional `level` | 6 items on A4, 5 on 16:9 |
| `timeline` | `title`, `{label, body}` items; optional `level` | 5 items on A4, 4 on 16:9 |
| `comparison` | `title`, left/right labels and bodies; optional `level` | exactly two sides |
| `question_grid` | `title`, string `items`; optional `level` | 2–8 questions on A4, 2–4 on 16:9; auto-numbered in two columns |
| `numbered_items` | `title`, `{label, body}` items; optional `level` | 2–5 rows on A4, 2–4 on 16:9; number, label, and body use the same `small` typography role as table cells |
| `hypothesis` | `label`, `body` | full-width provisional proposition |
| `decision` | `label`, `body` | full-width agreed statement |
| `checklist` | `title`, string `items`; optional `level` | 2–6 checks on A4, 2–4 on 16:9; two-column grid |
| `diagram` | `variant`, `eyebrow`, variant payload; optional `title`, `level`, `caption` | full-width row; variants `steps`, `boundary`, `pipeline`, `layers`, `cycle`; max 2 `accent: true` focal nodes; see [diagram-grammar.md](diagram-grammar.md) |

`title` renders as `#`. Titled components default to `##`; set `level: 3` for `###`. Configure each level's size, leading, and spacing through design tokens so content YAML does not carry visual styling.

`pages` only create intentional physical page breaks; they do not define sections. Keep related sections in the same page by adding a `heading` row, and split content across pages only when a page break improves readability or a limit is exceeded.

Do not add undeclared fields. Table row lengths must match the header column count.

Valid multi-column row:

```yaml
columns:
  - {type: metric, label: "A", value: "12", caption: "첫 번째 지표"}
  - {type: metric, label: "B", value: "24", caption: "두 번째 지표"}
```

Invalid multi-column row: a `text` component beside a `metric` component. Put them in separate rows instead.

Use semantic components instead of emulating them with a generic table:

```yaml
- type: numbered_items
  title: "주요 논의사항"
  items:
    - {label: "범위", body: "가상 기능의 포함 범위를 정합니다."}
    - {label: "일정", body: "더미 검토 일정을 확인합니다."}

- type: decision
  label: "결정문"
  body: "샘플 A안을 기준으로 다음 화면을 구성합니다."
```
