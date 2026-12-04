# Editorial Diagram Grammar (` ```diagram <variant> `)

Native ReportLab vector diagrams styled after [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) — flat editorial geometry, zero drop shadows, crisp hairline borders, strict density budgets, and at most **1–2 focal accent nodes** per diagram.

## Editorial rules

1. **Deletion over decoration**: Include only nodes that carry distinct meaning. If a 3-column Markdown table communicates the same information, use a table instead.
2. **1–2 focal accents max**: Mark focal nodes with trailing ` *` on at most **2** nodes/zones/stages/layers per diagram. `diagram_components.py` rejects diagrams exceeding 2 accents.
3. **Zero slop**: No shadows, no gradients, no rainbow palettes. Neutral `diagramPaper` (`#F5F5F5`), `diagramPaper2` (`#ECECEC`), `diagramInk` (`#2D3142`), and `diagramMuted` (`#4F5D75`) from the active `.ttl` skin carry structure; `diagramAccent` (`#BF4520`) marks only the focal point.

## Variant selection

| When you need to show… | Fence | Capacity (A4 / 16:9) |
|---|---|---|
| Sequential progression, optional checklist card (`items:`), optional base bar (`foundation:`) | ```` ```diagram steps ```` | 2–5 nodes / 2–4 nodes |
| Core vs external boundary zones with nested cards or divided blocks (`~divided`) | ```` ```diagram boundary ```` | 2–4 zones / 2–3 zones |
| Compact multi-stage pipeline with per-stage I/O slots | ```` ```diagram pipeline ```` | 3–6 stages / 3–5 stages |
| Vertical architectural tiers with optional peer items and flow direction | ```` ```diagram layers ```` | 2–5 layers / 2–4 layers |
| Closed recurring feedback loop or flywheel | ```` ```diagram cycle ```` | 3 or 4 nodes |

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

## 16:9 Slide Mode (`--layout slide`)

When rendering with `--layout slide` (`assets/layout/slide.ttl`, `13.333" × 7.5"`), `DiagramFlowable` automatically scales typography and padding (`1.35×`) for conference-room projection, and every slide must carry one top `#` or `##` headline (`20.5pt Bold`):

- Keep **one diagram per slide** (optionally paired with one concise `> [!important]` callout or `> [!decision]` takeaway bar).
- Add `--export-png-dir <dir> --png-dpi 144` to `scripts/render_md.py` to generate exact `1920×1080` PNG slides ready for Keynote, PowerPoint, or Google Slides (`--png-dpi 288` for 4K `3840×2160`).
