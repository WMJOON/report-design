# report-design

**Markdown(`.md`) 문서를 기준 입력**으로 삼고, **`layout/*.ttl` (고정 레이아웃·타이포그래피)** 과 **`theme/*.ttl` (폰트·컬러)** 을 직교 분리해 **한국어 A4 문서·강의교재·브리프**와 **16:9 발표 슬라이드 PDF(`1920×1080` PNG 출력 지원)**를 생성하는 Agent Skill입니다.

```text
DDS (.ttl) ─▶ render.py ─▶ Markdown (.md) [또는 일반 Obsidian .md]
                                │
                                ▼ scripts/render_md.py + layout/*.ttl + theme/*.ttl
                A4 PDF / 16:9 슬라이드 PDF (+ 1920×1080 PNG) + 5종 벡터 다이어그램
```

## 출력 샘플 갤러리

실제 렌더링된 A4 문서(핸드북·RFC·주간 브리프)와 16:9 슬라이드(전용 표지 + 고정 리딩 라인) 샘플은 [**`docs/` (Output Showcase)**](docs/README.md) 에서 확인할 수 있습니다.

## `diagram-design` 기반 벡터 다이어그램 철학

`report-design`은 [**cathrynlavery/diagram-design**](https://github.com/cathrynlavery/diagram-design)의 에디토리얼 다이어그램 문법과 시각 원칙을 ReportLab 네이티브 벡터 엔진으로 구현해 활용합니다.

- **그림자·그라데이션 없는 플랫 기하 구조**: 중립 `diagramPaper`(`#F5F5F5`), `diagramInk`(`#2D3142`), `diagramMuted`(`#4F5D75`)로 구조를 표현하고, 불필요한 장식 요소를 제거해 목표 밀도 4/10을 유지합니다.
- **강조 색상 절제(1~2노드 제한)**: `diagramAccent`(`#BF4520`)는 다이어그램당 최대 1~2개의 핵심 노드(`*`)에만 허용하며, 검증기가 초과 사용을 자동 차단합니다.
- **한글 타이포·테마 일체화**: 외부 SVG/브라우저 캡처 없이 ReportLab 벡터 도형과 `Noto Sans KR`로 직접 조판되므로 A4 인쇄물과 16:9 슬라이드(`1920×1080`) 모두에서 선명한 벡터 품질을 유지합니다.

## 레퍼런스 & 예시 모음

### 레퍼런스 가이드 (`skills/report-design/references/`)

| 문서 | 다루는 내용 |
|---|---|
| [markdown-guide.md](skills/report-design/references/markdown-guide.md) | Markdown 문법 매핑, `{layout, theme}.ttl` 계약, Document Heading / Slide Headline 규칙 |
| [diagram-grammar.md](skills/report-design/references/diagram-grammar.md) | `steps`, `boundary`, `pipeline`, `layers`, `cycle` 펜스 DSL 문법 및 16:9 스케일 규칙 |
| [diagram-catalog.md](skills/report-design/references/diagram-catalog.md) | 표 vs 다이어그램 선택 기준과 `diagram-design` 스타일 12종 실전 레시피 |
| [slide-patterns.md](skills/report-design/references/slide-patterns.md) | 16:9 발표 슬라이드 구성 6대 아키타입 템플릿(전용 표지 + 고정 리딩 라인) |
| [theme-customization.md](skills/report-design/references/theme-customization.md) | 커스텀 `.ttl` 컬러 테마 작성법, WCAG 대비비 규칙, 복사 가능한 프리셋 |
| [dds-integration.md](skills/report-design/references/dds-integration.md) | `document-design-system`(DDS) `<!-- dds {...} -->` 주석 승격 및 Obsidian 문법 호환 가이드 |

### 예시 템플릿 (`skills/report-design/examples/`)

- [sample-handbook.md](skills/report-design/examples/sample-handbook.md) — A4 3페이지 종합 핸드북 (`steps`, `boundary`, `pipeline`, `layers`, `cycle`, 표, 체크리스트, DDS 결정문)
- [sample-slides.md](skills/report-design/examples/sample-slides.md) — 16:9 5슬라이드 발표 덱 (전용 표지 + 고정 리딩 라인 본문 4장 + `1920×1080` PNG)
- [sample-architecture-rfc.md](skills/report-design/examples/sample-architecture-rfc.md) — 기술 아키텍처 제안서 RFC (`corporate` 테마 + DDS 주석 + `boundary` + `layers` + `pipeline`)
- [sample-weekly-brief.md](skills/report-design/examples/sample-weekly-brief.md) — 1페이지 주간 운영 브리프 (`metrics` + `steps` + `cycle` + 체크리스트)

## 주요 기능 (`v0.3.0`)

- **직교 `{layout, theme}.ttl` 정본**:
  - `assets/layout/document.ttl` (고정): A4 캔버스·여백 + 계층형 Heading 타이포(`H1 20.5pt > H2 13.5pt > H3 10.5pt > H4 9.5pt > Body 8.9pt > Small 7.6pt`), `H1` 최대 1회 및 계층 건너뜀(`H1 → H3` 등) 자동 차단
  - `assets/layout/slide.ttl` (고정): 16:9 캔버스·여백 + 전용 표지(`Cover 32pt`) + 고정 리딩 라인 본문 헤드라인(`SlideHeadline 20.5pt > Subhead 12.5pt`), 모든 슬라이드에 헤드라인 1개 필수 강제
  - `assets/theme/{editorial,corporate}.ttl` (커스터마이징): `rd:fontFamily`와 문서·다이어그램 컬러 팔레트만 선언 (`scripts/ttl_loader.py`가 WCAG 대비비 검증 및 테마 내 타이포 혼입 차단)
- **Markdown 직접 렌더링 + DDS 호환 (`scripts/render_md.py`)**:
  - 일반 Markdown, Obsidian 콜아웃(`> [!decision|hypothesis|important]`)·위키링크·`- [ ]` 체크리스트, 자동 비율 표 지원. `---`는 문서에서 가로 구분선, 슬라이드에서 슬라이드 구분이며, 문서의 쪽 나눔은 `<!-- pagebreak -->`로 표기
  - `document-design-system`(DDS)의 `<!-- dds {"semantic": [...]} -->` 주석을 숨김 처리하면서 `Decision`→결정문 배지, `Assumption`/`Claim`→가설 박스, `Policy`/`Constraint`/`Risk`/`Rationale`→콜아웃으로 자동 승격

## 설치

```bash
npx skills add WMJOON/report-design
```

또는 스킬 폴더를 직접 복사합니다.

```bash
cp -R skills/report-design ~/.claude/skills/
```

한국어 렌더링을 위해 `NotoSansKR-Regular.ttf`, `NotoSansKR-SemiBold.ttf`, `NotoSansKR-Bold.ttf`를 `~/Library/Fonts/`에 두거나 실행 시 `--font-dir`로 경로를 지정합니다.

## 사용 예시

A4 문서 PDF:

```bash
uv run --with reportlab --with pypdf --with rdflib python3 skills/report-design/scripts/render_md.py \
  --input skills/report-design/examples/sample-handbook.md \
  --layout document --theme editorial \
  --output ./output-handbook.pdf
```

16:9 슬라이드 PDF + `1920×1080` PNG 슬라이드:

```bash
uv run --with reportlab --with pypdf --with rdflib python3 skills/report-design/scripts/render_md.py \
  --input skills/report-design/examples/sample-slides.md \
  --layout slide --theme editorial \
  --output ./output-slides.pdf \
  --export-png-dir ./slides-png \
  --png-dpi 144
```

## 라이선스

MIT
