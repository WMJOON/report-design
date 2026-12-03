# Editorial Diagram Grammar (`type: diagram`)

Vector ReportLab diagrams styled after [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) — flat editorial geometry, zero drop shadows, crisp hairline borders, strict density budgets, and at most 1–2 focal accent nodes per diagram.

## Editorial rules

1. **Deletion over decoration**: Include only nodes that carry distinct meaning. If a 3-column `table` communicates the same information, use `table` instead.
2. **1–2 focal accents max**: Set `accent: true` on at most **2** nodes/zones/stages/layers per diagram. The renderer rejects diagrams exceeding 2 focal accents.
3. **Zero slop**: No shadows, no gradients, no rainbow palettes. Neutral `paper` (`#F5F5F5`), `paper_2` (`#ECECEC`), `ink` (`#2D3142`), and `muted` (`#4F5D75`) carry structure; `accent` (`#BF4520`) highlights only the focal point.
4. **Full-width row only**: `diagram` must occupy a single-column row.

## Common fields

| Field | Required | Purpose |
|---|---|---|
| `type` | yes | Always `diagram` |
| `variant` | yes | One of `steps`, `boundary`, `pipeline`, `layers`, `cycle` |
| `eyebrow` | yes | Top-left uppercase or structured diagram header inside the paper container |
| `title` | no | Optional section heading above the diagram container |
| `level` | no | `2` (default) or `3` when `title` is set |
| `caption` | no | Optional explanatory caption below the diagram container |

## Variant selection

| When you need to show… | Use `variant` | Capacity (A4 / 16:9) |
|---|---|---|
| Sequential progression, phases, optional checklist card, optional base layer | `steps` | 2–5 nodes / 2–4 nodes |
| Core vs external boundary zones with nested cards or divided blocks | `boundary` | 2–4 zones / 2–3 zones |
| Compact multi-stage pipeline with explicit per-stage input/output slot | `pipeline` | 3–6 stages / 3–5 stages |
| Vertical architectural tiers with optional peer items and flow direction | `layers` | 2–5 layers / 2–4 layers |
| Closed recurring feedback loop or flywheel | `cycle` | 3 or 4 nodes |

## Variant schemas

### 1. `steps`

Horizontal equal-height cards with optional connecting arrows (`connect: true` by default), optional stacked item pills (`items` inside a `paper_2` card), and an optional full-width `foundation` bar underneath.

```yaml
- type: diagram
  variant: steps
  eyebrow: "PROGRESSION · 단계별 흐름과 공통 기반"
  nodes:
    - eyebrow: "STEP 01"
      title: "설계 출발"
      body: "목적과 출력 형식을\n먼저 정의"
      footer: "범위 · 완료 조건 합의"
      accent: true
    - eyebrow: "STEP 02"
      title: "연결 및 검증"
      body: "이전 출력을 다음 입력으로\n병렬 연결"
      footer: "자동 / 검토 / 수동 분해"
    - eyebrow: "STEP 03"
      title: "자산의 3가지 조건"
      items:
        - "1. 나중에 찾을 수 있다"
        - "2. 다른 산출물과 연결된다"
        - "3. 생성 과정을 추적한다"
  foundation:
    title: "최소 공통 레이어 (2가지 표준)"
    body: "1) 표준 저장 경로·스키마  +  2) 반복 공용 모듈"
```

### 2. `boundary`

Left-to-right zone containers with nested sub-cards (`style: cards`, default) or hairline-separated text blocks (`style: divided`). Supports relative `width` weights per zone and `tone: paper_2 | white`.

```yaml
- type: diagram
  variant: boundary
  eyebrow: "BOUNDARY · 고정 코어 vs 외부 주입 분리"
  zones:
    - title: "코어 규약 (고정)"
      accent: true
      style: cards
      items:
        - title: "필수 구조"
          body: "산출물 섹션 · 고유 로직"
        - title: "선택 규칙"
          body: "세부 품질 기준"
    - title: "외부 주입 (가변)"
      tone: paper_2
      style: cards
      items:
        - title: "공유 경로 설정"
          body: "출력 경로 · 네이밍 규약"
        - title: "실행 맥락"
          body: "목적 · 시점 · 담당자"
    - title: "출력 및 검수"
      tone: white
      style: divided
      items:
        - title: "일관된 초안"
          body: "초안은 자동 생성"
        - title: "최종 검수"
          body: "자동화 ↔ 유지보수 균형"
```

### 3. `pipeline`

Compact horizontal stages with aligned internal hairline dividers and explicit I/O slot (`slot_label`, default `"출력:"`, plus `slot_value`).

```yaml
- type: diagram
  variant: pipeline
  eyebrow: "PIPELINE · 6단계 독립 검증 흐름"
  stages:
    - {eyebrow: "01 Collect", title: "collect", slot_value: "raw/"}
    - {eyebrow: "02 Score", title: "score", slot_value: "metrics.csv"}
    - {eyebrow: "03 Review", title: "review [HITL]", slot_value: "판단·승인", accent: true}
    - {eyebrow: "04 Draft", title: "draft", slot_value: "draft.md"}
    - {eyebrow: "05 Publish", title: "publish", slot_value: "release/"}
```

### 4. `layers`

Vertical stack of full-width architectural tiers. Optional `direction: none | down | up` draws centered arrows between tiers. Optional `items` (2–4 strings) renders evenly distributed peer boxes on the right side of the tier.

```yaml
- type: diagram
  variant: layers
  eyebrow: "LAYER STACK · 플랫폼 계층 구조"
  direction: down
  layers:
    - label: "01 · INTERFACE"
      title: "접점 계층"
      items: ["CLI", "웹 콘솔", "문서 출력"]
    - label: "02 · ORCHESTRATION"
      title: "검증 및 조율 계층"
      body: "규약 검증 · 승인 게이트"
      accent: true
    - label: "03 · STORAGE"
      title: "표준 저장 계층"
      tone: muted
      items: ["토큰 YAML", "레이아웃 스키마", "산출물 아카이브"]
```

### 5. `cycle`

Closed 3-node or 4-node orthogonal loop with directional arrows and an optional short `center_label`.

```yaml
- type: diagram
  variant: cycle
  eyebrow: "IMPROVEMENT LOOP · 순환 개선 구조"
  center_label: "지속 자산화"
  nodes:
    - {eyebrow: "01", title: "실행", body: "개별 방식으로 문제 해결"}
    - {eyebrow: "02", title: "공유", body: "결과물이 아닌 방법을 기록", accent: true}
    - {eyebrow: "03", title: "승격", body: "반복 패턴을 공용 규약화"}
    - {eyebrow: "04", title: "인정", body: "공유 기여를 조직 성과로 연결"}
```

## 16:9 Presentation Slide Patterns

When rendering with `layouts/presentation.yaml` (`13.333" × 7.5"`), `DiagramFlowable` automatically scales typography and padding (`1.35×`) for slide projection:

- **One diagram per slide**: Pair with `title` (on slide 1) or `heading` (with `eyebrow`), plus at most one short takeaway (`callout` or `decision`) beneath the diagram.
- **Tighter horizontal budgets**: `steps` 2–4 nodes, `boundary` 2–3 zones, `pipeline` 3–5 stages, `layers` 2–4 tiers, `cycle` 3–4 nodes.
- **Slide PNG export**: Add `--export-png-dir <dir> --png-dpi 144` to `render_design_system.py` to generate exact `1920×1080` PNG slides ready for Keynote/PowerPoint/Google Slides (or `--png-dpi 288` for 4K `3840×2160`).

