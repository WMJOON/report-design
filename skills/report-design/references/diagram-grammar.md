# Editorial Diagram Grammar (` ```diagram <variant> `)

Native ReportLab vector diagrams styled after [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) — flat editorial geometry, zero drop shadows, crisp hairline borders, strict density budgets, and at most **1–2 focal accent nodes** per diagram.

## Editorial rules

1. **Deletion over decoration**: Include only nodes that carry distinct meaning. If a 3-column Markdown table communicates the same information, use a table instead.
2. **1–2 focal accents max**: Mark focal nodes with trailing ` *` on at most **2** nodes/zones/stages/layers/items per diagram. `diagram_components.py` rejects diagrams exceeding 2 accents.
3. **Zero slop**: No shadows, no gradients, no rainbow palettes. Neutral `diagramPaper` (`#F5F5F5`), `diagramPaper2` (`#ECECEC`), `diagramInk` (`#2D3142`), and `diagramMuted` (`#4F5D75`) from the active `.ttl` skin carry structure; `diagramAccent` (`#BF4520`) marks only the focal point.
4. **Flat cards by default (v0.9.5)**: white node cards in native diagrams (tree, steps, boundary, …) draw no drop shadow, only the hairline border. To bring the faint shadow back for one diagram, add `shadow=on` to the fence: ```` ```diagram tree shadow=on ````. `shadow=off` is the default; options other than those in rules 4, 5, 8 and 9 and `wrap=on` (tree) are rejected, and `shadow=on` is rejected on the SVG variants (process, matrix, architecture, schema), which never draw shadows.
5. **Label scale (v0.9.7)**: ```` ```diagram <variant> label=85% ```` shrinks every text in one diagram (node titles, subtitles, chips, value labels, edge labels, eyebrow) on native and SVG variants alike. Boxes are measured from the smaller text, so fewer wrapped lines give shorter boxes. Whole percentages 70–100% only (no enlarging: line, height and count limits are tuned at 100%). No text may come out below **4.0pt** (one ~15% step under the smallest text the limits already print, a slide matrix chip of 5.2pt drawn at ~90%); a smaller scale stops with `use label=NN% or more`. The scale multiplies the layout's diagram text size (rule 6). The lowest usable percentage follows the smallest text a diagram draws, and the error names it: since v0.9.9 every diagram at body-size text allows 70% (since v0.9.11 the smallest text is the meta step, 6.76pt on A4 and 8pt on 16:9; v0.9.9-v0.9.10 an SVG chip of 5.8 / 6.9pt; until v0.9.8 A4 process, schema and matrix and 16:9 matrix needed about 77%). An overflow fit (rule 6) multiplies the label scale and keeps the same 4.0pt floor. The floor is checked on the nominal size, before a figure is scaled down to its height (a slide process is drawn down to 85%, then re-fitted, rule 6). All sizes are the rule 6 ladder sizes. The diagram `title:` line and the caption of SVG diagrams are drawn outside the figure at full size. Character limits of native diagrams grow as 1/scale, rounded down (16:9 tree subtitle 24 → 28 at 85%, 29 at 82%; the outside `title:` limit stays); counts (steps, levels, children) do not change. SVG diagrams check measured widths, so the smaller text is taken into account automatically. Edge labels of architecture and schema never sit on an earlier label: a label that would collide moves along its segment or to another segment of the same edge. A label on a vertical segment sits beside the line, not on it (v0.9.11, diagram-design rule 2): its text starts 4pt (8px on a 1920px slide) from the line on its white-out box, right side first, then left; a side spot must clear every node, every earlier label, every line and every zone / group border (its white-out box never masks one). **Parallel stems (v0.9.12, diagram-design rule 3)**: vertical runs that share a gap between columns and overlap in height (several edges leaving one node side, or arriving at one) get their own channels at least 6pt apart (12px on a 1920px slide at 1:1; a figure drawn smaller shrinks it with everything else); runs that do not overlap in height keep the v0.9.11 3pt nudge. The stems are ordered for the fewest crossings (two lines on top of each other count as three), then so that every labelled stem has a place for its label, then for the narrowest gap those places need, then shorter runs nearer the target. A stem's label goes beside it on the target side where the stems nearer the target have already turned, else (v0.9.13, mixed up- and down-going stems) on its own last horizontal run into the target when no other horizontal line runs within half a label height of it, else outside the outermost stem. The room beside a stem is counted from its own channel, so an outer stem asks 6pt less per channel. A label beside a line must also be nearer its own line than any other line (by 4pt). When the gap is too narrow for the channels and those labels, the figure is laid out once more with the wider gap it needs (at most half a column); past that the text gets smaller by the ratio fit (rule 6) only while it stays at or above 85% of the layout size (other overflow fits count, `label=NN%` does not; the slide process drawing floor), else the gap only widens for the channels. A lone vertical line whose label has no side place moves sideways within its gap (up to 60pt, its turns kept, off every node, no new crossing, 6pt from other vertical lines, 4pt from zone borders). A label with no side place first tries a spot on its own horizontal runs (v0.9.13; clear of every other line, node, label and zone border, nearer its own line than any other); only a label still without a place goes on the vertical line, masked, with a stderr warning (widen the gap or shorten the label). A label on a horizontal segment stays on the line. `process` edges carry no labels.
6. **Diagram text in three steps = layout body / small / small x 8/9 (v0.9.11; ladder since v0.9.9, 16:9 since v0.9.7)**: on every layout (A4, A4 landscape, 16:9) every diagram text, native and SVG, of every variant and chart, is one of three sizes from the layout TTL's `typography`: **title** = `body` (node, card, table and chart-row titles, a `process` card title, `matrix` row names and column heads, and zone / group / lane / frame titles), **sub** = `small` (subtitles, descriptions, edge labels, values, cells, fields, `matrix` value chips), **meta** = `small` x 8/9 (eyebrows, chips, step numbers, legends, captions, axis ticks, dates, `gantt` column ticks, `process` step names, `matrix` identifiers and references; a panel eyebrow is meta in every variant, `matrix` included).

   | Layout | title (node, zone / group / lane) | sub (subtitle, edge label, value) | meta (eyebrow, chip, legend, caption, axis) |
   |---|---|---|---|
   | A4, A4 landscape (body 8.9, small 7.6) | 8.9pt | 7.6pt | 6.76pt |
   | 16:9 (body 10.5, small 9) | 10.5pt | 9pt | 8pt |

   These are the largest sizes: a diagram is scaled down only when it does not fit its page or cell, never up, and every fit scales the whole figure, so the three steps keep their ratio (a diagram prints at most three sizes, all times one fit scale). Zone, group, lane and frame titles share the title size and differ from node titles by weight and colour: Semibold in the muted grey (the accent for a focal zone) against Bold ink node titles. Until v0.9.10 each role kept a tuned ratio to the anchor of its group, so one 16:9 diagram printed up to 6 sizes (architecture 10.5 / 9.75 / 9 / 8.21 / 7.94 / 6.88pt, a tree eyebrow 8.63pt against an architecture one 8.21pt), and a process lane name was a subtitle (9pt) and a schema frame label a legend (7.94pt). The title roles of the dense grids: a `process` card title and a `matrix` row name / column head are titles (= body); a process description is a subtitle (= small). Until v0.9.8 A4 kept a fixed ladder (native node title 9.5pt, SVG 8.4pt, native subtitle 7.9pt) and 16:9 `process` (title 9.9pt) and `matrix` (A4 text) were exceptions; until v0.9.6 slides used a fixed 1.35 (native, node title 12.8pt) and 1.45 (SVG, 12.2pt). Native charts (bar, dot, line) are native diagrams and follow the ladder. **Overflow fit (v0.9.10; replaces the v0.9.9 fallback to v0.9.8 sizes)**: an SVG diagram (architecture, schema, process, matrix) that breaks a size limit at the layout size — a height limit (matrix full-size height, 16:9 architecture 350pt), a description over its line count, a text wider than its box, a slide process below 85% after its lane padding — is laid out again at text x a computed scale, never searched: the measure that broke gives available / needed, and wrapping wastes part of a line, so the allowed lines count only the width they actually hold. The figure is measured again; when the same measure still overflows, its two measurements give needed = fixed part + scaled part and the scale where needed = available; at most 3 re-layouts. Ladder ratios stay; nothing grows. stderr `text fitted to NN% (… 100%->89%, 89%->84%)`. A figure that keeps its limits but not the space is still scaled as a drawing (paddings and legends shrink with it, which keeps its text larger than a smaller-text re-layout). The floor is the smallest text at 4.0pt (`label=NN%` x fit): the floor scale is tried once, and only a figure that still overflows is an error naming the space, the scale reached, the scale it needs and the alternatives (wider cell, fewer rows / lanes / steps, shorter text). On A4 an SVG figure that would leave its heading and description behind (the group does not fit the page, or the rest of page 1 under the cover block) is scaled down by the ratio that fits, its smallest text not below 4.0pt; otherwise the figure starts the next page. **Native overflow fit (v0.9.11)**: native diagrams (steps, boundary, pipeline, layers, cycle, timeline, gantt, quadrant, compare, tree, funnel, pyramid, venn, bar, dot, line) use the same ratio helper (`scripts/ratio_fit.py`). A text that overflows its place — a chart label over 2 lines, labels or end labels that leave too little room for the plot, a quadrant axis label over its gutter, a funnel/pyramid title over 2 lines, a venn title or centre label over its circle — is laid out again at text x available / needed (stderr `text fitted to NN%`). A native diagram that makes its 16:9 slide taller than the frame (alone or in a `columns` / 2x2 cell, whose row is equalized again) is drawn smaller itself, no longer the whole slide with its text cards: laid out at width / f and drawn at f = available / needed, so it keeps the full width and its padding shrinks with the text; a wider layout is never taller, so the first ratio fits, and up to 2 more steps on the line through the last fitting and overflowing measurements take back room (stderr `drawn at NN% to fit NNpt (… ) (slide N)`). On A4 a native diagram taller than the page (a LayoutError before) is drawn at the ratio that fits it, and one that would leave its heading behind shrinks like an SVG figure. No text below 4.0pt (`label=NN%` x text fit x drawing scale); a diagram that still overflows at that floor is an error naming its width, the scale it needs and the alternatives (wider cell, fewer nodes, shorter text, its own slide). A funnel/pyramid band narrower than 24pt is a geometric limit and stays an error (`use a wider cell`). The slide shrink remains for bodies that overflow because of text.
7. **Names without a subtitle are centred (v0.9.7)**: an architecture node with no subtitle puts its name on the box's optical centre (below the chip in chip mode), with one Hangul centre for every node, so boxes of the same height share one baseline. Nodes with a subtitle keep their placement. **v0.9.11**: centring applies only to a row whose nodes all lack a subtitle; in a row with a subtitled node every name sits on that node's baseline right under the chip (7pt [+ chip + 2.6pt] + title size below the box top), so the names of one row line up. A subtitle token without Hangul/CJK letters (an identifier such as `act:repeated_message_guard`, or a Latin word) is never split: wider than its box, it triggers the overflow fit (rule 6) and the figure's text is laid out smaller. Only when it does not fit even at the 4.0pt floor is the figure laid out again from the layout size with the identifier breaking after `:` `_` `-` `.` `/` (stderr `… so it breaks after : _ - . /`); a part between separators still wider than the box is an error naming it. Hangul words still break by characters.
8. **One scale for a set of diagrams (v0.9.8)**: a figure taller than its cell is scaled down to fit (rule 6), each by its own amount, so slides with the same structure and different row counts print different text sizes (subtitle 6.8 / 8.1 / 9 / 9pt for 6 / 5 / 3 / 2 rows in `columns 2 4/6`). ```` ```diagram architecture group=arch-flow ```` draws every diagram with the same key at the smallest scale any of them needs: all members get the same text size and node widths, and a member with fewer rows is not stretched (its row gaps stay as at the default, the rest of the cell stays empty below; add `fill=height`, rule 9, to fill it at the group scale). `scale=fixed` is one unnamed group for the whole deck. The key is 1–32 letters, digits, `-` or `_`; use one of the two options once per fence. `architecture` and `schema` only (16:9 and A4); `process` (lane-padding fit, 85% floor), `matrix` and native diagrams are rejected (native diagrams fit their slide by the v0.9.11 native overflow fit, rule 6; a group of native diagrams is not supported yet). The render takes two passes only when a group is present (the first measures); without the options output is unchanged. No text may come out below 4.0pt after the group scale; the error names the group and the member that set the scale (give that member a taller cell or fewer rows, or split the group). A group member that is taller than its cell at the group scale stops the render; when a whole slide is scaled down to fit (stderr `scaled to NN%`), its group member no longer matches and a warning says so. Combine with `label=NN%` for a smaller text at the same time.
9. **Fill the slide height (v0.9.11, 16:9)**: ```` ```diagram architecture fill=height ```` makes the figure's frame reach the bottom of the slide body, or of its `columns` / 2x2 cell, when the figure is shorter (a one-row architecture used to fill ~40% of it). The text keeps its size, and a `group=` member keeps its group scale (each member fills its own cell). The free height is measured as in the slide overflow fit (frame minus headline minus body) and goes to the parts of the figure that may grow, the same rule for every variant: row gaps (`architecture` with 2+ rows, `schema`; the 2x cap of rule 8 is lifted), node height up to 1.6x with the text re-centred (`architecture`, half of the free height on 2+ rows), lane padding (`process`, no cap), row height up to 1.6x (`matrix`, cells already centred), and the gaps of a `tree` (root to level 2, level 2 to its children, between children; cards keep their size). What these cannot take is split above and below the content inside a frame of the full height, so nodes are never stretched past 1.6x. A one-row `schema` only centres. Variants: `architecture`, `schema`, `process`, `matrix`, `tree`; other native diagrams already grow their cards to the slide (rejected with a message). `fill=off` turns it off for one fence; the layout TTL default is `rd:diagramFillHeight` (`slide.ttl`: `false`). A4 layouts ignore it with a stderr warning (a page flows, so there is no fixed body height; a deck written for 16:9 still renders on A4). Without the option output is unchanged.
10. **Whole chunks in narrow cards (v0.12.1)**: native diagram text does not break inside a number with its unit (`12,000건`) or a Latin word when the chunk fits the card; `steps` titles also keep Hangul words whole. Only a `steps` figure with a chunk that does not fit changes, in this order: card side padding (A4 down to 4.5pt, 16:9 to 6.75pt), arrow gap (14pt / 18pt), text size (A4 down to 7.0pt, 16:9 to the meta size), a break between the number and its unit, and last a break between characters. This text shrink is an exception to the three steps of rule 6: it applies to every text of the same role in that figure, so one very long title word can make the titles smaller than the subtitles (shorten the word or use a wider cell). An eyebrow that cannot fit does not move the cards.

## Variant selection

| When you need to show… | Fence | Capacity (A4 / 16:9) |
|---|---|---|
| Sequential progression, optional checklist card (`items:`), optional base bar (`foundation:`) | ```` ```diagram steps ```` | 2–5 nodes / 2–4 nodes |
| Core vs external boundary zones with nested cards or divided blocks (`~divided`) | ```` ```diagram boundary ```` | 2–4 zones / 2–3 zones |
| Compact multi-stage pipeline with per-stage I/O slots | ```` ```diagram pipeline ```` | 3–6 stages / 3–5 stages |
| Vertical architectural tiers with optional peer items and flow direction | ```` ```diagram layers ```` | 2–5 layers / 2–4 layers |
| Closed recurring feedback loop or flywheel | ```` ```diagram cycle ```` | 3 or 4 nodes |
| Dated milestones on one axis | ```` ```diagram timeline ```` | 3–6 / 3–5 milestones |
| Task bars over column ticks (weeks, months) | ```` ```diagram gantt ```` | 2–12 / 2–10 columns, 2–8 / 2–5 tasks |
| Two-axis 2×2 positioning | ```` ```diagram quadrant ```` | 4 / 2 items per quadrant |
| Alternatives side by side against shared criteria | ```` ```diagram compare ```` | 2–4 options, 2–6 / 2–4 criteria |
| Hierarchy or org chart | ```` ```diagram tree ```` | 3 levels; 2–8 children by cell width (5 in any cell, see §10), 3 grandchildren each; `wrap=on` for two rows |
| Narrowing conversion stages | ```` ```diagram funnel ```` | 3–6 / 3–4 levels |
| Foundation-to-apex levels | ```` ```diagram pyramid ```` | 3–6 levels, A4 and 16:9 (v0.9.8; e.g. a 5- or 6-step severity scale) |
| Overlap of 2–3 domains | ```` ```diagram venn ```` | 2–3 sets |
| Current-state system map, zones and flows | ```` ```diagram architecture ```` | ≤4 columns |
| Tables/entities with fields and relations | ```` ```diagram schema ```` | ≤3 columns |
| Compare amounts across categories; signed change; a change split into 2–3 components | ```` ```diagram bar ```` | 2–12 / 2–7 rows, 1–3 series |
| One value per row at 2–4 points in time (share, rate) | ```` ```diagram dot ```` | 2–12 / 2–7 rows, 2–4 series |
| Change over many periods (quarterly margin, a trend of 3+ points) | ```` ```diagram line ```` | 3–16 / 3–10 points, 1–4 / 1–3 series |
| How collected items became the counted set, and what was removed | ```` ```diagram flow ```` | 1–6 / 1–5 sources, 1–4 stages |
| Size and make-up of one set, one dot per item | ```` ```diagram dotgrid ```` | 2–5 parts, 10–3,000 dots |
| Parts of one whole on one 100% bar | ```` ```diagram share ```` | 2–5 parts |
| Overlap counts between more sets than a venn holds | ```` ```diagram upset ```` | 2–6 / 2–5 sets, 2–10 / 2–8 rows |

## Variant syntax

### 1. `steps`

Horizontal equal-height cards with connecting arrows (`connect: false` to omit arrows), optional stacked white strips (`items: A ; B ; C`), and an optional spanning `foundation: Title | Body` bar underneath.

````markdown
```diagram steps
eyebrow: PROGRESSION · 단계별 흐름과 공통 기반
- STEP 01 | 설계 출발 | 목적과 출력 형식을\n먼저 정의 *
- STEP 02 | 연결 및 검증 | 이전 출력을 다음 입력으로\n병렬 연결
- STEP 03 | 자산의 3가지 조건 | items: 1. 나중에 찾을 수 있다 ; 2. 다른 산출물과 연결된다 ; 3. 생성 과정을 추적한다
foundation: 최소 공통 레이어 (2가지 표준) | 1) 표준 저장 경로·스키마  +  2) 반복 공용 모듈
```
````

Four-part lines (`- EYEBROW | Title | Footer | Caption`) render an internal hairline divider with bold footer + muted caption anchored to the bottom of each card.

### 2. `boundary`

Left-to-right zone containers declared with `[Zone Title]`. Append `*` for focal accent, `~muted` for `diagramPaper2` fill, or `~divided` for hairline-separated blocks instead of nested sub-cards.

````markdown
```diagram boundary
eyebrow: BOUNDARY · 고정 코어 vs 외부 주입 분리
[코어 규약 (고정) *]
- 필수 구조 | 산출물 섹션 · 고유 로직
- 선택 규칙 | 세부 품질 기준
[외부 주입 (가변) ~muted]
- 공유 경로 설정 | 출력 경로 · 네이밍 규약
- 실행 맥락 | 목적 · 시점 · 담당자
[출력 및 검수 ~divided]
- 일관된 초안 | 초안은 자동 생성
- 최종 검수 | 자동화 ↔ 유지보수 균형
```
````

### 3. `pipeline`

Compact horizontal stages with aligned internal hairline dividers and per-stage output slots (`- Eyebrow | Title | Output` or `- Eyebrow | Title | SlotLabel | Output`).

````markdown
```diagram pipeline
eyebrow: PIPELINE · 5단계 독립 검증 흐름
- 01 Collect | collect | raw/
- 02 Score | score | metrics.csv
- 03 Review | review [HITL] | 판단·승인 *
- 04 Draft | draft | draft.md
- 05 Publish | publish | release/
```
````

### 4. `layers`

Vertical stack of full-width architectural tiers. Optional `direction: down|up` draws centered vertical arrows. Append `items: A ; B ; C` for evenly distributed peer boxes on the right side of a tier.

````markdown
```diagram layers
eyebrow: LAYER STACK · 플랫폼 계층 구조
direction: down
- 01 · INTERFACE | 접점 계층 | items: CLI ; 웹 콘솔 ; PDF 출력
- 02 · CONTROL | 검증 및 조율 계층 | 규약 검증 · 승인 게이트 *
- 03 · STORAGE | 표준 저장 계층 ~muted | items: TTL 스킨 ; Markdown ; 아카이브
```
````

### 5. `cycle`

Closed 3-node or 4-node orthogonal loop with clockwise arrows and an optional short `center:` label.

````markdown
```diagram cycle
eyebrow: IMPROVEMENT LOOP · 순환 개선 구조
center: 지속 자산화
- 01 | 실행 | 개별 방식으로 문제 해결
- 02 | 공유 | 결과물이 아닌 방법을 기록 *
- 03 | 승격 | 반복 패턴을 공용 규약화
- 04 | 인정 | 공유 기여를 조직 성과로 연결
```
````

### 6. `timeline`

Milestones on one horizontal axis with an arrow: date above the dot, title and optional body below (`- Date | Title | Body`).

````markdown
```diagram timeline
eyebrow: MILESTONES · 가상 출시 일정
- 2099 Q1 | 문제 정의 | 사용자 인터뷰로 범위 확정
- 2099 Q2 | 시제품 | 핵심 흐름 2개 내부 시험
- 2099 Q3 | 공개 베타 | 가상 고객 30곳 배포 *
- 2099 Q4 | 정식 출시 | 요금제와 지원 체계 공개
```
````

### 7. `gantt`

`columns:` declares the tick labels; each task is `- Label | start-end` (1-based, inclusive) or `- Label | n` for one column. Spans outside the column count are rejected.

````markdown
```diagram gantt
eyebrow: SCHEDULE · 가상 6주 계획
columns: 1주 | 2주 | 3주 | 4주 | 5주 | 6주
- 요구사항 정리 | 1-2
- 핵심 기능 개발 | 3-5 *
- 공개 준비 | 6
```
````

### 8. `quadrant`

`x:` and `y:` take `low | high` labels (y high is at the top), optional `quadrants:` names in `top-left | top-right | bottom-left | bottom-right` order, and items `- Label | tl|tr|bl|br`.

````markdown
```diagram quadrant
eyebrow: PRIORITY MAP · 가상 과제
x: 노력 낮음 | 노력 높음
y: 영향 낮음 | 영향 높음
quadrants: 바로 실행 | 계획 수립 | 틈새 처리 | 보류
- 검색 속도 개선 | tl *
- 결제 흐름 재설계 | tr
- 도움말 보강 | bl
```
````

### 9. `compare`

`criteria:` names the rows; each option line is `- Title | value | value | …` with exactly one value per criterion. Row heights align across cards.

````markdown
```diagram compare
eyebrow: OPTIONS · 가상 저장소 구성안
criteria: 초기 비용 | 운영 부담 | 확장성
- A안 · 단일 서버 | 낮음 | 수동 백업 | 제한적
- B안 · 관리형 | 중간 | 자동 백업 | 높음 *
```
````

### 10. `tree`

Nested `- Title | Body` lines, two spaces of indent per level, exactly one unindented root, at most 3 levels. Third-level nodes render as indented muted cards under their parent; on 16:9 they take a title only.

**Second-level count by cell width (v0.9.8).** The number of children under the root follows the width the tree gets, derived from a readability floor: every second-level card keeps at least **6 Hangul title characters per line** at the 100% title size (a 16-character 16:9 title takes at most 3 lines). The count never drops below the old fixed limit of 5 and never exceeds 8 in one row. Measured inner widths:

| Layout | Full width | `columns 2 4/6` wide cell | `columns 2` cell | `columns 3` cell |
|---|---|---|---|---|
| 16:9 (title 10.5pt) | 818pt → **8** | 468pt → 5 | 374pt → 5 | 226pt → 5 |
| A4 (title 9.1pt) | 475pt → **6** | 272pt → 5 | 217pt → 5 | 132pt → 5 |
| A4 landscape | 722pt → **8** | 418pt → 5 | 341pt → 5 | 214pt → 5 |

`label=NN%` does not raise the count (counts are height and density budgets). More children than the row holds stop the render with the width, the count it holds and the options: a wider cell, `wrap=on`, or splitting the tree.

**`wrap=on` (v0.9.8).** ```` ```diagram tree wrap=on ```` puts second-level nodes that overflow the row into two rows; cards are sized for ⌈n/2⌉ per row: 6 in a half 16:9 cell become 3 + 3, 7 become 4 + 3, 11 at full width 6 + 5. Each row is centred under the root and its bus runs from its first to its last card centre. A spine drops from the root's centre through the centre gap of the first row to the second row's bus, so the tree is symmetric; for that an odd count puts the extra card in the second row when the first row would otherwise be odd (9 → 4 + 5, 5 → 2 + 3). With an even count and an odd row (6 → 3 + 3, 10 → 5 + 5) the centre card is in the way, so the spine steps half a card along the first row's bus to the nearest gap. No connector runs in the frame margin or across a card. Up to 16 children; each row must still fit the width rule. On 16:9 a second-level node in two rows takes at most 2 third-level nodes (with 3 the slide would be scaled to about 73%; with 2 a half-cell tree of 6 is scaled to about 87%). On a tree that fits one row, `wrap=on` changes nothing (same pixels). The two rows are taller; a tree that then overflows the slide is scaled like any other figure.

````markdown
```diagram tree
eyebrow: ORG CHART · 가상 조직
- 가상 사업부 | 방향과 예산
  - 제품팀 | 기획과 디자인
    - 기획 파트
  - 개발팀 | 서비스 구현 *
    - 서버 파트
```
````

### 11. `funnel` / 12. `pyramid`

Stacked trapezoid bands, top line first: `- Title`, `- Title | Body`, or `- Title | Value | Body`. Bodies sit in a right-hand column with leader lines. Funnel narrows downward; pyramid widens downward.

````markdown
```diagram funnel
eyebrow: CONVERSION · 가상 가입 퍼널
- 방문 | 10,000 | 광고와 검색 유입
- 가입 | 900 | 무료 체험 계정 생성 *
- 결제 | 210 | 유료 전환
```
````

### 13. `venn`

Two or three translucent circles; `- Title | Body` per set and an optional short `center:` label for the shared overlap. Bodies form a legend (below on A4, right-hand column on 16:9).

````markdown
```diagram venn
eyebrow: OVERLAP · 가상 역할 정의
center: 제품 리더
- 사용자 이해 | 인터뷰로 문제를 찾음
- 기술 이해 | 구현 비용을 판단 *
- 사업 이해 | 우선순위를 판단
```
````

Character limits for variants 6–13 and the shape-fit checks are listed in [markdown-guide.md §5](markdown-guide.md).

### 14. `bar`

Horizontal bars on a shared numeric axis with grid ticks and the value written at each bar end. Each row is `- Label | value` (numbers like `1.41`, `−4.56`, `1,240`; the unit goes in `unit:`, not in the value). Rows are drawn in the order written, so sort them yourself.

- **Simple**: all values ≥ 0 → bars in the theme `primaryColor`; a trailing ` *` turns that bar `diagramAccent` (at most 2).
- **Diverging**: any negative value → a zero line, increases in `primaryColor` to the right, decreases in `diagramAccent` to the left, values signed (`+310억`, `−240억`). ` *` then only bolds the row label, because color already encodes the sign.
- **Stacked**: `series: A | B` (2–3 names) and one value per series per row (`- Label | a | b`). Positive parts stack right of zero, negative parts left; series colors are `primaryColor`, `diagramAccent`, `diagramSoft` in that order. `total: 순증감` adds a dark dot at each row's sum and a legend entry; the value label shows the sum.

`decimals:` fixes the decimal places (default: the most written in any value, max 3). The last tick carries the unit.

````markdown
```diagram bar
eyebrow: DECOMPOSITION · 증감 = 시장 효과 + 점유 효과
series: 시장 효과 | 점유 효과
total: 순증감
unit: 억
- 클라우드 | 120 | 190
- 하드웨어 | 70 | -310
```
````

### 15. `dot`

Period comparison on one axis: `series:` names 2–4 points in time, each row gives one value per series. The first value is a hollow ring (`diagramMuted`), middle values small `diagramRule` dots, the last a filled `primaryColor` dot (`diagramAccent` for a ` *` row), joined by a rule-colored path. The row label at right reads `first → last` with the unit.

````markdown
```diagram dot
eyebrow: SHARE · 사업부 매출 비중 2097 → 2099
series: 2097 | 2098 | 2099
unit: %
- 하드웨어 | 46.0 | 38.5 | 31.2 *
- 클라우드 | 18.0 | 24.0 | 29.5
```
````

### 15b. `line`

Values over an ordered x axis (quarters, months, years), one line per series, on one y axis. Each row is `- x label | value` for one line, or with `series: A | B | C` one value per series (`- 2025Q3 | 11.7 | 3.1 | 2.6`). Rows are drawn left to right in the order written.

- Series look: 1st `primaryColor` solid line + circle, 2nd `diagramAccent` solid + square, 3rd `diagramMuted` dashed + circle, 4th `diagramSoft` dotted + square. Identity never depends on color alone; 2+ series also get a legend above the plot.
- Each line ends with a direct label `series value` at the right (values only for one series); labels that would collide are pushed apart.
- A trailing ` *` on one row (at most 1) shades that x position with `accent_tint` and colors its x label.
- The y axis includes 0 when all values share a sign and the nearest one is within half of the farthest; otherwise it fits the data. A 0 line is drawn when values cross zero. Never put two units on one chart: draw two charts instead.
- `height: 70%` (40–100%, v0.11.0) makes the plot area lower at the same text size and width, for a chart that should stay on the current page.
- x labels thin out (every 2nd, 3rd …) when they would overlap; the last label always shows.

````markdown
```diagram line
eyebrow: MARGIN · 최근 4개 분기 합산(TTM) 영업이익률
series: 클라우드 | 하드웨어 | 교육
unit: %
- 2098Q3 | 12.1 | 1.4 | 0.2
- 2098Q4 | 13.5 | 0.6 | 0.4 *
- 2099Q1 | 13.0 | 0.1 | 0.9
```
````

**Trend with change rate (one series, v0.11.0)**: four optional settings, all off by default.

- `labels: all` writes the value at every point instead of the end label (`end`, the default). Labels move off the line at valleys and steep steps.
- `value_title:` puts a heading over the plot; put the unit there and leave `unit:` out.
- `change: 제목` adds a panel below with the change from the previous point in %, computed from the values (one decimal, half up; the first point has none). Values it divides by must be positive.
- ` ~dashed` at the end of the last row(s) marks provisional values: dashed accent line, hollow marker, dashed bar and `*` after the number. Say in `caption:` what `*` means. Example: `examples/sample-line-change.md`.

````markdown
```diagram line
eyebrow: 가상 월별 문의
value_title: 문의 건수 (건)
labels: all
change: 전월 대비 증감률 (%)
- 1월 | 40
- 2월 | 52
- 3월 | 47
- 4월 | 88 ~dashed
caption: * 4월은 잠정치
```
````

When a chart and a table show the same numbers in one section, put the chart first and the table under it: the reader sees the shape, then checks exact values. Charts use only theme colors and never one color per category; if you need more than 3 stacked components, use a table. Example: `examples/sample-charts.md`.

### 15c. `svgchart` (SVG Plot in the common panel, v0.10.0)

````markdown
```diagram svgchart label=88%
eyebrow: TRUST CALIBRATION
path: figures/trust-calibration.svg
theme: inherit
data_kind: conceptual
caption: 실제 역량과 주관적 신뢰의 관계를 설명하기 위한 개념도.
```
````

The panel (background, border, radius, padding 12/10/11pt, eyebrow, left-aligned caption) is the same code as every native diagram; the file holds the **Plot only** (axes, data, regions, labels — no card, title or caption of its own). The Plot is measured at the panel's real inner width (width − 2×12pt) and scaled uniformly, aspect ratio kept; it is never promoted to full width, and panel + caption stay together (next column / page when short). It stays vector (no raster fallback). A plain `![caption](x.svg)` image is unchanged and gets no panel.

Fields: `eyebrow` (default `SVGCHART`), `path` (required; relative to the Markdown file, inside its folder; no absolute path, URL or `..` escape), `theme: inherit|preserve` (default inherit), `data_kind: conceptual|synthetic|measured` (appended to the caption as `[개념도 · 실측값 아님]`, `[가상 데이터]` or `[실측 · source (locator)]`), `source`, `source_locator` (both required for `measured`), `caption`. Fence options: `label=NN%` only (shadow, wrap, group and fill do not apply). `label=NN%` scales the **panel text** (eyebrow, caption); the Plot's own text scales with the Plot (viewBox ratio), so size its text for the column (~216pt inner width in Academic: 6.8–8.5pt works). Academic applies `rd:chartLabelScale` (88%) by default.

Theme roles (`theme: inherit`): an element with `data-rd-role="<role>"` gets that role's colour for the paint it uses (fill, stroke; a text or shape without paint gets a fill). `data-rd-fill` / `data-rd-stroke` set one property. Roles: `primary`, `primary-tint`, `accent`, `accent-tint`, `ink`, `muted`, `soft`, `rule`, `paper`, `paper-2`, `white`, resolved from the theme tokens (`primaryColor`, `diagramAccent`, `diagramAccentTint`, `diagramInk`, `diagramMuted`, `diagramSoft`, `diagramRule`, `diagramPaper`…); `primary-tint` = primary blended 88% with white. Only declared roles are mapped (no string replacement); an unknown role is an error; gradients and CSS rules are not mapped. `theme: preserve` keeps the file's colours and drops the role attributes. Fonts become the theme's DS fonts in both modes. Do not tell series apart by colour alone (solid/dashed lines, markers, direct labels).

Safety: a file over 512 KB, DOCTYPE/ENTITY, `<script>`, `<foreignObject>`, `<image>`, `<iframe>`, animation elements, event attributes, any `href` that is not `#id`, `url()` to a file or `@import` is an error. Characters with no glyph in the report fonts are warned.

Data nature: say what the figure is. `conceptual` = no data (no invented numeric ticks); `synthetic` = example values; `measured` = reported values with their source and locator. A published ECE is shown as the bar chart it is, not rebuilt into a reliability curve. Reference fixtures: `examples/sample-chart-panel.md` with `examples/figures/` (calibration regions with y=x line, step + line with delay band and intervention marker, reliability diagram where above the diagonal means under-confidence). Native `quadrant` and `bar decimals: 2` are reused for the behaviour quadrant and the measured ECE. Native data DSLs for these three plots are not provided; draw the Plot as SVG.

### 15d. `flow` · `dotgrid` · `share` · `upset` (survey charts, v0.12.0)

For reports that count collected items. Numbers are checked, never adjusted: a sum that does not add up stops the render and names the stage or set.

- **`flow`** (sources → stages, Sankey): `- source | 이름 | 값 [| 첫 단계에 남은 값]` (1–6 / 1–5), then `- stage | 이름 | 값` (1–4), each followed by its `- drop | 이름 | 값` lines (0–4 / 0–3: what was removed before that stage). Previous total − drops = stage. Give the 4th source value for every source or for none; without it the sources join in one column named by `total:` (default 전체), because which source lost what is unknown. A narrow cell holds fewer stages: an `--layout academic` column takes 2 (3 stages stop with a message).
- **`dotgrid`** (one dot = one item): `- 이름 | 값`, 2–5 parts, `shape: grid|ring`, 10–3,000 dots; `per: 10` makes one dot ten items (rounded; the legend then says 약).
- **`share`** (one 100% bar): `- 이름 | 값`, 2–5 parts of one whole; shares are computed (1 decimal, may not sum to exactly 100.0).
- **`upset`** (exclusive overlaps): `sets: A | B | C` (2–6 / 2–5), `- A + B | 값` = items in exactly A and B (2–10 / 2–8 rows), `other: 그 밖 | 값` for the combinations not listed, `totals:` one number per set (computed when there is no `other:`).

` *` marks the focal part (one in `dotgrid`/`share`, two in `flow`/`upset`). `unit:` as in `bar`.

````markdown
```diagram flow
eyebrow: METHOD · 수집에서 집계까지
unit: 건
- source | 게시판 가 | 700 | 400
- source | 게시판 나 | 300 | 200
- stage | 조사 대상 | 600
- drop | 다른 분야 | 400
- stage | 집계한 글 | 550 *
- drop | 겹친 글 | 50
basis: 게시판 2곳의 글 1,000건
asof: 2099년 12월 1일
source: [공개 목록](https://example.org/list)
check: direct
note: 제목에 분야가 없는 글은 빠졌을 수 있음
```
````

### 15e. Evidence strip (v0.12.0)

Optional lines inside the panel, under the figure: `basis:` 모수, `asof:` 시점, `source:` 출처 (`[이름](https://…)` is clickable), `check:` 확인, `note:` 주의. Works in every extended native variant (`timeline`, `gantt`, `quadrant`, `compare`, `tree`, `funnel`, `pyramid`, `venn`, `bar`, `dot`, `line` and the four above); not in `steps`/`boundary`/`pipeline`/`layers`/`cycle`, the SVG maps, `svgchart` (it has its own `source:`) or tables.

`check:` is how the author verified the number, and needs `source:`: `direct` 직접 집계, `original` 원문 확인 (filled marker); `reported` 보도로 확인, `unverified` 미확인 (hollow marker). Never write `direct` or `original` for a number read only in an article or abstract. Use `note:` for what the number excludes or cannot be compared with.

### 16. `architecture` (current-state system map)

Grouped zones, nodes and labeled orthogonal connectors, like a diagram-design architecture or IT current-state chart. Nodes sit on a grid (`열,행`, starting at `1,1`); zones span columns. Node text: A4 = a one-line title and up to 2 subtitle lines. On 16:9 (v0.9.3) a title that does not fit on one line wraps to 2 lines (after spaces, `·` or `,`) and a subtitle may take 3 lines; every box grows to the tallest text so nothing overlaps or is cut, text size is unchanged, and a diagram whose grown boxes exceed 350pt tall (text would drop below ~91%) is rejected with a clear error. A title needing 3 lines or a subtitle needing 4 is still rejected.

```diagram architecture
eyebrow: CURRENT STATE · 주문 처리 구조
caption: 주문 요청이 API를 거쳐 처리 영역과 외부 시스템으로 이어진다
- group 처리 영역 | 2 *
- group 외부 시스템 | 3
- 고객 앱 | 주문 요청 | 1,1
- 주문 API | 요청 검증·라우팅 | 2,1 *
- 결제 처리 | 승인·취소 | 2,2
- 재고 시스템 | 재고 확인 | 3,1
- 배송 시스템 | 출고 접수 | 3,2
- 고객 앱 > 주문 API | 주문 *
- 주문 API > 재고 시스템 | 조회
- 주문 API > 결제 처리 | 결제
- 결제 처리 > 배송 시스템 | 출고
- 결제 처리 > 고객 앱 | 결과 ~dashed
```

- Node: `- 제목 | 설명(선택) | 열,행` — the title names the node for edges, so titles must be unique. A trailing `*` makes it focal.
- Zone: `- group 라벨 | 시작열-끝열` (or one column `| 2`). `*` tints the zone with the accent.
- Edge: `- 출발 > 도착 | 라벨(선택)`. `*` draws it in the accent, `~dashed` dashes it (a return path).
- Kinds (optional): end a node line with `~이름` (`- 문의 제기 | 설명 | 1,1 ~Customer`, combinable with `*`) to colour it by meaning; see "Colour by meaning" below. Up to 6 kinds per diagram; each kind has a face colour plus a border dash pattern and 1–4 left stripes, so kinds still differ in black-and-white print. A legend (swatch + label per kind used) is drawn under the picture and wraps to extra rows; nodes without a kind stay plain.
- Edge label line break: a literal backslash-n inside an edge label breaks the line (`- 해결 안내 > 접수 확인 | 해결 안 되면\n담당자 연결`). At most 2 lines; a third line stops the render. Label boxes and gutters are sized from the widest line. Works for `schema` edges too.
- Edges leave a box side and bend in the gutter between columns; several edges on one side spread out. Boxes in the same row join with a straight line.
- Gap between columns (v0.9.10, `architecture` and `schema`): the gap holds the longest label of an edge between neighbouring columns with at least 10pt of line on each side of its label box (about 20px on a 1920px slide at the layout text size). Labels of edges within one column (in a row gap) or across 2+ columns (on a detour) do not set it. When the old gap was wide enough nothing changes. The gap takes at most half a column; a longer label makes the figure's text smaller through the v0.9.10 ratio fit (a 3-column schema with a 15-character label in the 4-of-10 cell comes out at about 69%). A wider gap leaves narrower boxes, so a subtitle may wrap to a second line.
- Routes keep off boxes (v0.9.10): a path that would cross a table or node (its own included) goes through the gaps between columns and the channels between rows instead (the shortest free route). Edges sharing a gap or channel are spread 3pt apart. When no free route exists (for example one row, A to C over B), the straight path stays and stderr warns `edge A > C crosses a box`; put B in another row.
- Text is set in points: node title ≈ body size, description and labels ≈ small size, so the picture reads with the surrounding text. A description wraps to at most 2 lines; a title that does not fit one line stops the render. Up to 4 columns fit A4 comfortably.

### 17. `schema` (DB / ontology schema)

Entity or table cards with field rows and constraint chips, joined by labeled relation arrows, like the diagram-design db-schema.

```diagram schema
eyebrow: SCHEMA · 주문 데이터 구조
frame: 정본 TTL · SHACL 검증
legend: 테이블 | 정본 범위 | 제약 | 참조 | 삭제가 전파되는 참조
- table 고객 | public | 1,1
  - id | PK | uuid
  - email | UQ | text
- table 주문 | public | 2,1 *
  - id | PK | uuid
  - customer_id | FK | uuid
  - status | NN | text
  - + 인덱스 2개
- table 주문 품목 | public | 2,2
  - order_id | FK | uuid
  - qty | NN | integer
- 주문 > 고객 | 고객 참조
- 주문 품목 > 주문 | 삭제 전파 *
```

- Table: `- table 이름 | 표지(선택) | 열,행`; the badge (for example a layer or schema name) sits in the header. `*` marks the focal table.
- Field row (indented): `- 이름 | 칩 | 값` (chip optional: `- 이름 | 값`). Chips are free text such as `PK`, `FK`, `NN`, `UQ`, `MAP`. A `FK` chip in the focal table takes the accent.
- Footer row (indented): `- + 75개 조합` (counts, "+ 3 more columns").
- Edge: `- 출발 > 도착 | 라벨`, with `*` / `~dashed` as in `architecture`.
- `frame: 라벨` draws a dashed scope box around all tables. `legend: true` adds a legend; `legend: a | b | c | d | e` renames its five items (card, frame, chip, relation, accent relation).
- A value that does not fit next to its chip stops the render with the offending line.

### Colour by meaning (`~이름`, 3 layers)

Architecture and process nodes take a colour from what they *are*, not from a hex value. Three layers keep that apart:

1. **Palette** — each theme TTL (`assets/theme/*.ttl`) defines eight named visualization colours `rd:viz<Name><Face|Line|Band>` (rose, orange, amber, green, teal, blue, violet, magenta): face = light fill, line = border/text, band = stripe. This palette is separate from the document colours (primary, accent) and from the diagram-accent tokens; its lightness and chroma are matched (OKLCH) and only the hue varies, tilted slightly warm in `editorial` and cool in `corporate`.
2. **Meaning** — a concept is a `skos:Concept` with a `skos:prefLabel` (@ko/@en) and `rd:semanticColor rd:vizBlue` (a palette name, never a hex). Optional cues: `rd:dashPattern "3,2"`, `rd:stripes 2`. Vocabulary: `assets/ontology/viz-vocabulary.ttl`; SHACL: `assets/ontology/viz-shapes.ttl`.
3. **Document** — `~Customer` on a node refers to a concept by local name; label, colour and cues come from TTL.

Lookup for `~Name`, first hit wins: a `kinds:` line of the block, then project concept files (frontmatter `concepts: ./my-concepts.ttl, ./more.ttl`, or `render_md.py --concepts my.ttl`, repeatable; `--concepts` files come first, then frontmatter, in the order written), then the built-in concepts. A project concept silently overrides a built-in one of the same name. A name declared both in a `kinds:` line and in a project concept file is an error; an unknown name is an error with the line path.

Built-in concepts (`assets/ontology/viz-concepts.ttl`; not tied to any domain): `Customer` 고객 (blue), `AiAgent` AI 상담사 (green), `HumanAgent` 담당자 (violet), `System` 시스템 (teal), `Data` 데이터 (amber), `Policy` 정책 (magenta), `Risk` 위험 (rose), `External` 외부 (orange).

Direct form, no TTL needed: `kinds: customer=고객 화행 @blue | ai=AI 상담사 화행 @green` then `~customer` / `~ai`. `@blue` is a palette name; `@#DCEBFA` is a hex face colour that must keep 4.5:1 with the description text (otherwise a line-path error); omit `@…` for the neutral grey auto look. A hex face keeps its hue: the border and band colours are derived in OKLCH at the palette's line (L .46) and band (L .60) lightness, so a light purple face gets a dark purple line. A kind with a colour (`@name`, `@#hex` or a concept colour) is filled even when it is the first kind; only kinds without a colour take the grey auto look. `kinds:` accepts up to 6 entries.

**Chip and band styles (`kind-style:`).** `kind-style: full` (default, unchanged) paints face colour, border dash and left stripes. `kind-style: chip` draws a white card with a short colour chip at the top of the node (white letters on the line colour); `kind-style: band` draws a white card with a wide left band whose stripe count differs per kind (border dash stays as a second cue). Both keep a non-colour cue, so they read in greyscale. The chip text is, in order: `:CODE` at the end of the `kinds:` entry (`customer=고객 화행 @blue :CUS`, 1–4 characters, either side of `@…`), `rd:chipLabel` on the concept in the TTL (1–4 characters; the built-ins use CUS, AI, HUM, SYS, DAT, POL, RSK), or the first three characters of the kind name in capitals. Chips must be unique per diagram in chip style (duplicates stop the render); a chip over 4 characters or an unknown `kind-style` value stops the render with the line path. In `full` and `band` styles chips are not drawn. Example: `examples/sample-concepts.md`.

Start a project file from the built-ins and check it:

```
python3 scripts/init_concepts.py my-concepts.ttl --from Customer,AiAgent   # or --all; refuses to overwrite
python3 scripts/validate_concepts.py my-concepts.ttl                       # SHACL Core, needs pyshacl
```

The generated file ends with a commented example for a new concept. Rendering also checks every concept it reads and stops with `my-concepts.ttl#Customer: …` on a missing label, a colour outside the palette, or bad cues. Example: `examples/sample-concepts.md` + `examples/sample-concepts.ttl`. Checks: `tests/test_concepts.py`.

### 18. `process` (lane × step: who does what, with which data and tool)

A grid of lanes (responsible teams, top to bottom) and steps (left to right). Each node shows the lane code, a title, what goes in → out, the tool, and IN/OUT data chips; connectors leave a node on the right and enter the next one from above or below with one right-angle bend (diagram-design process style, drawn as SVG at body-size text).

```diagram process
eyebrow: PROCESS · 가상 주문 처리
caption: 검수 단계 두 곳을 지나 출고된다
lanes: CUS=고객 | OPS=운영팀 | FIN=재무
steps: 주문 | 확인 | 배정* | 포장 | 결제 | 종료
data: DB=기록 | LS=작업목록 | FL=문서 | TB=거래표
kinds: gate=검수 단계 @blue
- CUS | 1 | 주문 접수 | 장바구니→주문 | 쇼핑몰 | out:DB
- OPS | 2 | 주문 확인 | 주문→승인 | 지원 데스크 | in:DB out:DB ~gate
- OPS | 3 | 재고 배정 | 승인→피킹표 | 재고 시스템 | in:DB out:LS *
- OPS | 4 | 포장 | 피킹→출고 | 포장대 | in:LS out:FL
- FIN | 5 | 결제 확인 | 출고→청구 | 결제 게이트 | in:FL out:TB ~gate
- CUS | 6 | 수령 | 청구→종료 | 앱 | in:TB
- CUS,1 > OPS,2
- OPS,2 > OPS,3 | focal
- OPS,3 > OPS,4
- OPS,4 > FIN,5 | trigger
- FIN,5 > CUS,6
```

- `lanes: 코드=이름 | …` (code 1–4 letters/digits, shown on every node of the lane); `steps: 이름 | …` (numbered automatically; a trailing `*` marks the one focal step); `data: 코드=이름 | …` (chip codes of up to 3 characters, at most 5; chip colours come from the visualization palette in declaration order and the legend is drawn automatically).
- Node: `- 레인코드 | 단계번호 | 제목 | 설명 | 도구 | in:코드 out:코드` — description, tool and chips are optional (leave a field empty with `||` to skip it but keep a later one). Trailing `*` = the one focal node (accent border and code chip); `~이름` = kind, resolved exactly like architecture (see "Colour by meaning"). Title, description and tool each take one line and stop the render with the line path when they do not fit the node.
- Arrow: `- 레인코드,단계 > 레인코드,단계 | 종류` with kind `normal` (default, grey), `focal` (accent; set automatically for arrows into or out of the focal node) or `trigger` (dashed). Arrows go to a later step, or to another lane in the same step (straight up/down); an arrow to an earlier step, or from a node to itself, stops the render. Routing: an arrow takes the classic route (out of the right side, along its lane, into the top/bottom of the target) while that is clear; when it would touch another node or lie on another target's line, it is routed around instead — out of the node, along the free tracks between the lane rules and the free channels between step columns, into the target (left side for a lane-mates). Rerouted lines keep at least 3pt from every card, but only when that costs at most 1.15× the length-plus-bends of the 1.5pt route; otherwise (and when no 3pt route exists) the 1.5pt route is used, so clearance never buys a long detour. A rerouted line leaves by the right side (it may turn 2pt out, in the near side of the column gap) or by the bottom/top side facing the target; the side facing away from the target costs two extra stubs, so a line to a later column or lower lane does not loop over the top of its source. Arrows to the same node merge into one shared line before the target; lines to different targets never overlap, except that lines leaving the same node may share its first stub (a fork), so a node's other lines never force a detour. If no free route exists the render stops — move a node.
- Lane chip colours: `lanes: CHT=대화창 @amber | SCN=시나리오 @blue | SYS=연동 시스템 @#C8E6C9` (or `~Concept`, using the concept's colour). The lane chip inside each card becomes a solid chip in the colour's line tone with white letters, the code under the lane name takes the same colour, cards stay white and the lane bands keep the neutral grey. **Lanes (structure: position, left header, band) and colours (style: `lanes:` `@colour`, `kinds:` `@colour`) are independent layers**: a chip takes the colour of what it points to (lane chip = lane colour, kind chip = kind colour), nothing forces a node chip to match its lane, and lane and kind colours may differ freely. Add `lane-tint: on` to tint each coloured lane band with a very light tone of its colour (default off). `@#hex` uses the same hue-keeping rule as `kinds:` (and must keep 4.5:1 with the description text); lanes without a colour keep the grey chip, so inputs without `@` render exactly as before.
- Kind style: `kind-style: full|chip|band` works as in `architecture` (default `full` = current look). `chip` keeps the card white and puts the kind's chip (`:CODE`, `rd:chipLabel`, or the first 3 letters of the name; same rules and duplicate check as architecture) in the chip slot at the top-left **instead of** the lane code chip (never both): in one lane, a node `~customer` shows a blue CUS chip and a node `~ai` a green AI chip, while a node without `~kind` keeps its lane chip (lane colour from `lanes: … @colour`, or grey). The legend then has a `KINDS` row (only the kinds used); lane identity stays in the left lane header (code chip in the lane colour, tinted band). Lane colours (`lanes:`) and kinds (`kinds:`, `~kind`) are fully independent data: neither inherits the other's colour or code. The "instead of" behaviour applies to `chip` only; in `full` and `band` the lane chip is always kept. Both chips side by side (lane chip at the top-left, kind chip at the top-right) is one switch: `CHIP_REPLACES_LANE = False` in `svg_diagrams.py`; `band` keeps the card white and draws a wide left band whose stripe count differs per kind. `~kind` syntax is unchanged and still selects the kind of a node.
- Text rhythm: letters inside chips are centred on the chip (equal space above and below; the vertical centre is computed from the theme font file by `scripts/font_metrics.py`, so a new font in `FONT_PROFILES` is corrected automatically, see theme-customization), and the visible gap between a card title and its description is 0.54× the title size (the architecture ratio).
- Long text: the description and tool lines wrap to at most 2 lines each inside the text width (stripes and band are subtracted from it). A literal `\n` (the same one edge labels use) forces a line break; the rest wraps only at spaces (whole words, balanced line lengths); a word wider than the box is cut by characters, never leaving a lone character, a line starting with `· , . )` or ending with `(`. A third line, or a title wider than one line, still stops the render.
- Card height: each card is as tall as its own content (chip, title, its description/tool lines, its data-chip row) and sits centred in the lane, so flow arrows still attach at the lane centre line; the lane is as tall as its tallest card. The chip-to-title gap is 0.54em of the title size, like the title-to-description gap.
- Limits (checked before rendering): A4 2–5 lanes and 3–6 steps (at 6 steps a title fits about 7 characters); A4 landscape (`--layout landscape`) 2–4 lanes and 3–10 steps (a card is about 57pt wide at 10 steps vs 62pt at the portrait 6-step limit, so titles up to about 7 characters still fit; 11 would drop below that); 16:9 2–4 lanes and 3–8 steps (4 lanes since v0.9.2: the lane padding drops from 10pt to 4pt so the grid keeps about 97% of its natural text size on a slide). Three lanes plus headline, lead and legend fill a slide; the text size on slides equals the A4 size so a wide grid stays readable. On slides a caption line costs about 34pt of diagram height.
- Tests: `tests/test_process.py`. Example: `examples/sample-process.md`.

### 19. `matrix` (item rows × state columns, value chips per cell)

A table-like grid: rows are items (a request type, a feature), columns are states (an order status, a phase), and each cell holds 0–3 short value chips coloured by value. Use it when the content is "which response applies to which item in which state" — a `process` with one lane per item runs out of lanes and column width.

```diagram matrix
eyebrow: 요청 유형별 상태 대응(가상)
caption: 칩 색은 대응 종류. 빈 칸은 해당 없음
cols: 입금 확인 | 포장 | 출고
values: OK=바로 처리 @green | CHK=조건 확인 후 처리 @amber | AGT=담당자 연결 @violet | TBD=[정책 검토 중]
row: R1 | 주문 취소 | shop.purchase.void_ask
row: R2 | 배송지 변경 | shop.shipto.addr_update
- R1 | 1 | OK | A-2-1
- R1 | 2 | CHK, AGT | A-2-1
- R2 | 3 | AGT, TBD | A-3-2
```

- Rows: `row: 코드 | 이름 | 식별자` (one per line; the identifier is optional) or the short form `rows: 코드=이름 | 코드=이름`. The header shows the name in bold and the dotted identifier (letters, digits, `.`, `_`, `-`) under it in small grey type. The header column is as wide as the longest name/identifier, at most 30% of the width. A name wraps at spaces (≤2 lines); an identifier breaks **only after a `.`** (≤2 lines) so a copied identifier never loses a character, and a single part wider than the header stops the render.
- Columns: `cols: 이름 | 이름 | …` (numbered 1… in the header, label ≤2 lines). Cells refer to a column by its number.
- Values: `values: 코드=라벨 @색 | …` (code 1–4 letters/digits, ≤6 values). `@name` (palette) or `@#hex` as in `kinds:`; a hex fill must keep 4.5:1 with the description text, and every chip label (drawn in the value's line colour on its face) must keep 4.5:1 on its fill. No colour = neutral grey chip.
- Cells: `- 행코드 | 열번호 | 값코드, 값코드 | 참조` — 1–3 value codes, the reference (`3-1-2`, small grey text at the chip line's right end, or on its own line when there is no room) is optional. Leave an empty cell out: nothing is drawn. Errors (unknown row/value, column out of range, a cell given twice, a value repeated in a cell, more than 3 chips) stop the render with the line path.
- Chips flow left to right and wrap inside the cell; a label wider than the cell wraps at spaces to 2 lines, a third line stops the render. The legend lists the values actually used, each with the number of cells that use it, plus a note when references are shown.
- Limits: A4 2–16 rows × 2–4 columns; A4 landscape 2–12 × 2–6; 16:9 2–10 × 2–6 (v0.9.2; a cell with 3 chips wraps and a 10-row matrix with such cells may exceed the full-size height and stop with a clear error). A value label of about 15 Korean characters (`처리 경로 변경: 다른 메뉴 안내`) fits one line at 6 landscape columns (about 97pt each). Reference mark (v0.9.4): the small reference text stays on the last chip line only when at least 1.2 em (A4 ≈ 6pt, slide ≈ 9pt) is clear between the last chip and the text; otherwise it moves to its own line under the chips and the row grows (a reserved reference column was rejected: it would narrow every cell and change single-chip cells that never collided). Cells that already had room keep their shape; a row that grows can push the matrix over the height limit, which then stops with the usual error. A matrix taller than what prints at full size (A4 640pt, landscape 420pt, 16:9 340pt since v0.9.3, was 280pt) stops the render instead of being shrunk; on a slide the figure may take the whole body under the headline, so a matrix of 337pt is drawn at about 93% of the nominal text size (label 9.0pt → ~8.4pt) and the limit never lets it go below ~90% (nine rows of three chips fit, ten do not); measured: 12 × 6 landscape with one long chip per cell is about 355pt, with three chips per cell about 404pt (short row names). A heading and its one paragraph stay on the figure's page only while the whole group is ≤88% of a page (`GLUE_FILL_LIMIT`): on A4 landscape keep the matrix under about 350pt (the 12 × 5 example is 329pt), otherwise it prints at full size but the heading and paragraph stay on the page before.
- Tests: `tests/test_matrix.py`. Example: `examples/sample-landscape-matrix.md` (12 rows × 5 columns, one landscape page with its heading).

## 16:9 Slide Mode (`--layout slide`)

When rendering with `--layout slide` (`assets/layout/slide.ttl`, `13.333" × 7.5"`), `DiagramFlowable` automatically scales padding (`1.35×`) and derives its typography from the layout's body and small sizes (rule 6; A4 too since v0.9.9) for conference-room projection, and every slide must carry one top `#` or `##` headline (`20.5pt Bold`):

- Keep **one diagram per slide** (optionally paired with one concise `> [!important]` callout or `> [!decision]` takeaway bar).
- Add `--export-png-dir <dir> --png-dpi 144` to `scripts/render_md.py` to generate exact `1920×1080` PNG slides ready for Keynote, PowerPoint, or Google Slides (`--png-dpi 288` for 4K `3840×2160`).
