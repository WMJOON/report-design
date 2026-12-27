# report-design

Markdown(`.md`) 파일 하나로 **한국어 A4 보고서**와 **16:9 발표 슬라이드**를 PDF로 만들어 주는 Agent Skill입니다. 슬라이드는 `1920×1080` PNG로도 받을 수 있습니다.

글은 평소처럼 Markdown으로 쓰고, 흐름이나 구조를 보여 줄 곳에만 짧은 다이어그램 블록을 넣으면 됩니다. 글꼴 크기, 여백, 색상은 스킬이 정해진 규칙대로 맞춰 줍니다.

| 16:9 슬라이드 | A4 문서 | A4 가로 |
| :---: | :---: | :---: |
| ![슬라이드 예시](docs/samples/sample-slides-16x9-3.png) | ![A4 예시](docs/samples/sample-handbook-a4-1.png) | ![A4 가로 예시](docs/samples/sample-landscape-diagrams-a4-1.png) |

| A4 Academic 2단 | 벡터 차트 패널 | 수식 블록 |
| :---: | :---: | :---: |
| ![Academic 2단 예시](docs/samples/sample-academic-a4-1.png) | ![차트 패널 예시](docs/samples/sample-chart-panel-a4-1.png) | ![수식 예시](docs/samples/sample-math-a4-1.png) |

더 많은 출력 예시는 [`docs/` 샘플 모음](docs/README.md)에 있습니다.

---

## 이런 분께 맞습니다

- Markdown이나 Obsidian으로 쓴 글을 **보낼 수 있는 PDF**로 바로 바꾸고 싶은 분
- 슬라이드 도구를 열지 않고 **글만 써서 발표 자료**를 만들고 싶은 분
- 문서마다 디자인이 달라지지 않게 **같은 규칙으로 일관되게** 출력하고 싶은 분
- 에이전트(Claude Code, Codex 등)에게 보고서·발표 자료 작성을 맡기고 싶은 분

## 4단계로 시작하기

### 1. 한글 글꼴 준비

[Noto Sans KR](https://fonts.google.com/noto/specimen/Noto+Sans+KR)의 아래 세 파일이 필요합니다.

- `NotoSansKR-Regular.ttf`
- `NotoSansKR-SemiBold.ttf`
- `NotoSansKR-Bold.ttf`

macOS라면 `~/Library/Fonts/`에 두면 자동으로 찾습니다. 다른 곳에 두었다면 실행할 때 `--font-dir 글꼴폴더`를 붙여 주세요.

### 2. 스킬 설치

```bash
npx skills add WMJOON/report-design
```

또는 이 저장소의 스킬 폴더를 직접 복사해도 됩니다.

```bash
cp -R skills/report-design ~/.claude/skills/
```

에이전트에서 쓸 때는 "이 md를 A4 보고서로 만들어 줘", "이 내용을 16:9 슬라이드로 만들어 줘"처럼 요청하면 됩니다.

### 3. 실행 환경 준비 (둘 중 하나)

필요한 패키지는 `reportlab`, `pypdf`, `rdflib`, `svglib`(SVG 그림용)이고 Python 3.10 이상이 필요합니다.

**방법 A. 가상환경에 설치 (권장)**: 스킬 폴더 안에 `.venv`를 만들고 패키지를 한 번 설치합니다. 시스템 Python은 건드리지 않습니다.

```bash
bash skills/report-design/scripts/setup_venv.sh
```

- uv가 있으면 uv로, 없으면 표준 `python3 -m venv`로 만듭니다. 3.10 이상인 Python을 알아서 찾고, uv가 있으면 없는 버전도 내려받습니다.
- 끝나면 패키지 버전, PNG 출력 도구(`pdftoppm`), 한글 글꼴이 준비됐는지 알려 줍니다.
- 다시 만들려면 `--force`, Python을 직접 고르려면 `PYTHON=/path/to/python3.12`를 앞에 붙입니다.
- 이후에는 `skills/report-design/.venv/bin/python`으로 실행합니다.

```bash
skills/report-design/.venv/bin/python skills/report-design/scripts/render_md.py \
  --input skills/report-design/examples/sample-handbook.md \
  --output ./handbook.pdf
```

**방법 B. uv로 바로 실행**: [uv](https://docs.astral.sh/uv/)가 있으면 설치 없이 실행할 때마다 필요한 패키지를 받아 씁니다. 아래 예시는 이 방식입니다.

### 4. 직접 실행해 보기

**A4 문서**

```bash
uv run --with reportlab --with pypdf --with rdflib python3 skills/report-design/scripts/render_md.py \
  --input skills/report-design/examples/sample-handbook.md \
  --output ./handbook.pdf
```

**16:9 슬라이드 + PNG**

```bash
uv run --with reportlab --with pypdf --with rdflib python3 skills/report-design/scripts/render_md.py \
  --input skills/report-design/examples/sample-slides.md \
  --layout slide \
  --output ./slides.pdf \
  --export-png-dir ./slides-png
```

`slides-png/` 폴더에 슬라이드마다 `1920×1080` PNG가 한 장씩 생깁니다.

---

## Markdown 쓰는 법

### A4 문서

일반 Markdown 그대로 쓰면 됩니다. 제목 단계만 지켜 주세요.

- `#`(또는 frontmatter의 `title`)은 문서 제목으로 **한 번만** 씁니다.
- 그 아래는 `##` → `###` → `####` 순서로 내려갑니다. `##` 다음에 바로 `####`처럼 단계를 건너뛰면 렌더링 전에 알려 줍니다.
- `#####`·`######`는 H4 모양으로 나옵니다.
- 표 칸 안에서 줄을 바꾸려면 `<br>`을 씁니다.
- `---`는 얇은 가로 구분선이 됩니다. 쪽을 넘기고 싶으면 `<!-- pagebreak -->`를 씁니다.
- 섹션이 쪽 끝에서 잘리지 않게 하려면 `--section-break fit`(또는 frontmatter `section_break: fit`)을 씁니다. `#`/`##` 섹션이 현재 쪽에 다 들어가면 그대로 두고, 넘칠 때만 새 쪽에서 시작합니다. 섹션마다 무조건 새 쪽을 쓰려면 `h2`(`h3`이면 `###`에서도)를 씁니다. A4 문서에만 적용됩니다.
- 같은 수치를 차트와 표로 함께 보일 때는 차트를 위에, 표를 아래에 둡니다.
- 제목이 쪽 맨 아래에 혼자 남지 않도록, 제목은 항상 다음 내용과 함께 넘어갑니다.

### 수식 블록 (v0.10.0)

`$$`만 있는 줄로 열고 `$$`만 있는 줄로 닫으면 가운데 정렬된 벡터 수식이 됩니다(A4 문서·가로 문서). 외부 LaTeX는 쓰지 않고 matplotlib MathText로 그립니다. 수식을 쓰는 문서에만 matplotlib가 필요하며 `bash scripts/setup_venv.sh`가 설치합니다.

```
$$
RAIR=\frac{36}{36+4}=90\%
$$
```

- 지원: `+ - =`, `\times \div`, `\frac`, 첨자·거듭제곱, `\sum \prod`, `\alpha \sigma \mu \in \geq \leq`, `\mathrm{}`, `\text{}`(v0.11.0부터 두 명령 안에 한글 가능: `\text{하루 매출}`), `\log \exp`, `\left|x\right|`, `\qquad`, `90\%`.
- 미지원: 문장 속 `$...$`(그대로 글자로 나옴), 한 줄 `$$x$$`, `\[...\]`, `align`·`\\`·`&`, 수식 번호·참조, `\text{}`·`\mathrm{}` 밖의 한글, `columns` 칸 안의 수식, 슬라이드.
- 오류는 입력 파일과 여는 `$$`의 줄 번호를 알려 주고 PDF를 만들지 않습니다. 가용 폭보다 넓으면 줄여서 맞추되 8pt 아래로 내려가면 수식을 나누라고 안내합니다.
- 크기·간격은 layout TTL의 `rd:mathFontSize`(기본은 본문 크기: A4 8.9, Academic 9.5. 범위 8–72), `rd:mathSpaceBefore`·`rd:mathSpaceAfter`(기본 10, 0–72)로 바꿉니다.

예시: [`sample-math.md`](skills/report-design/examples/sample-math.md), [`sample-math-edge.md`](skills/report-design/examples/sample-math-edge.md)

### 가로 문서와 표 옵션 (v0.4.0)

- `--layout landscape`: A4 가로 문서입니다. 글자 크기와 제목 단계는 세로 문서와 같고, 칼럼이 많은 표에 맞습니다.
- 아래 세 표 옵션은 기본으로 꺼져 있어, 켜지 않으면 출력이 v0.3과 같습니다.
  - `--table-merge auto`: 표 앞쪽 열의 빈 칸을 위 칸과 세로로 합칩니다. 왼쪽 칸이 모두 빈 칸일 때만 합치고, 긴 묶음은 6행 이하의 같은 크기로 나눠 쪽을 넘길 수 있게 합니다. 첫 열 빈 칸이 "값 없음"을 뜻하는 표에는 쓰지 마세요.
  - `--table-align section`: 같은 `#`/`##` 절 안에서 칼럼 수가 같고 머리글이 같거나 칼럼별 폭 비율이 비슷한(12% 이내) 표들의 칼럼 폭을 맞춥니다.
  - `--table-grid 12`: 표의 칼럼 경계를 본문 폭을 N칸으로 나눈 격자선에 맞춰, 칼럼 수가 다른 표도 선이 같은 자리에 오게 합니다(2..24, 0은 끔).
- 세 옵션을 모두 켠 가로 문서 예시: `skills/report-design/.venv/bin/python skills/report-design/scripts/render_md.py -i skills/report-design/examples/sample-landscape-table.md -o sample-landscape-a4.pdf --layout landscape --table-merge auto --table-align section --table-grid 12` ([샘플 PDF](docs/samples/sample-landscape-a4.pdf), [샘플 모음](docs/README.md))
- 가로 문서에 다이어그램을 넣은 예시: `skills/report-design/examples/sample-landscape-diagrams.md`를 `--layout landscape`로 렌더링하면 `process`(레인 3개·단계 8개)·`architecture`·`compare`·`timeline`·`gantt`가 쪽마다 제목과 함께 놓입니다 ([샘플 PDF](docs/samples/sample-landscape-diagrams-a4.pdf), [샘플 모음](docs/README.md))

### 16:9 슬라이드

`---`로 슬라이드를 나누고, 슬라이드마다 헤드라인을 하나씩 둡니다.

````markdown
---
title: 분기 운영 리뷰
subtitle: 2099년 4분기 · 가상 데이터
---

---

## RESULT :: 자동 검증 도입 후 재작업이 절반으로 줄었습니다

헤드라인 바로 아래 문단은 리드 문단이 됩니다. 결론을 한두 문장으로 먼저 말해 주세요.

```columns 2
### 무엇이 달라졌나
- 단계마다 독립 검증 게이트를 두었습니다.
- 수치 계산은 스크립트에 맡겼습니다.
|||
> [!important] 핵심 원칙
> 사람이 원문과 대조한 뒤 최종 승인합니다.
```
````

- frontmatter(맨 위 `---`로 감싼 `title`, `subtitle`) 바로 뒤에 `---`를 한 번 더 두면 첫 장이 **표지 슬라이드**가 되고, 본문은 다음 장부터 시작합니다. 이 `---`를 빼면 표지 제목과 첫 헤드라인이 한 장에 겹쳐 오류가 납니다.
- `## EYEBROW :: 헤드라인`처럼 쓰면 `::` 앞부분이 헤드라인 위의 작은 머리말(eyebrow)이 됩니다.
- 헤드라인 **바로 아래 문단**은 조금 큰 회색 글씨의 **리드 문단**으로 표시됩니다.
- 헤드라인이 없거나 두 개인 슬라이드는 렌더링 전에 알려 줍니다. 슬라이드 안의 소제목은 `###`을 씁니다.
- 내용이 적은 슬라이드도 아래가 비지 않도록 카드와 다이어그램이 화면 높이에 맞춰 늘어납니다.

### Academic 2단 조판 (v0.10.0)

`--layout academic` 은 제목 블록과 개요(`## 개요`/`## Overview`)만 전체 폭이고, 그 아래 본문 전체가 하나의 연속 2단 흐름(왼쪽 → 오른쪽 → 다음 쪽)이다. 본문 중간 전체 폭 띠·`flow: wide`·자동 승격·절 바뀜 쪽나눔은 없다. `<!-- flow: … -->` 는 진단만 하고 실행하지 않으며 `<!-- pagebreak -->` 는 `rd:honorExplicitPageBreaks true` 가 아니면 경고와 함께 무시한다. 수식·5행 이하 표·그림은 쪼개지 않고, 긴 표는 행 단위로 나누며 머리글을 반복한다. 마지막 쪽만 단 균형을 맞춘다. 토큰과 한계는 SKILL.md 의 "Academic two-column layout" 참고. 예: `skills/report-design/examples/sample-academic.md`, `skills/report-design/tests/fixtures/academic-layout.md`.

예시: [`sample-academic.md`](skills/report-design/examples/sample-academic.md) → [`sample-academic-a4.pdf`](docs/samples/sample-academic-a4.pdf)(3쪽), 표·수식·차트를 모두 넣은 [`academic-layout.md`](skills/report-design/tests/fixtures/academic-layout.md).


### 벡터 차트를 공통 패널에 (v0.10.0)

````markdown
```diagram svgchart label=88%
eyebrow: TRUST CALIBRATION
path: figures/trust-calibration.svg
theme: inherit
data_kind: conceptual
caption: 실제 역량과 주관적 신뢰의 관계를 설명하기 위한 개념도.
```
````

SVG 파일에는 Plot(축·영역·선·라벨)만 담습니다. 배경·테두리·eyebrow·캡션은 bar·quadrant 같은 네이티브 다이어그램과 같은 코드가 그려서 모양이 같습니다. `theme: inherit` 이면 `data-rd-role="primary|accent|accent-tint|…"` 를 테마 색으로 바꾸고, `preserve` 는 파일의 색을 그대로 둡니다. `data_kind`(conceptual / synthetic / measured)는 캡션에 `[개념도 · 실측값 아님]` 처럼 붙고, measured 는 `source`·`source_locator` 가 필요합니다. 경로는 Markdown 파일 폴더 안만 허용하며, script·foreignObject·래스터 이미지·외부 참조는 오류입니다. 문법과 한계는 `skills/report-design/references/diagram-grammar.md` 15c, 예시는 `skills/report-design/examples/sample-chart-panel.md` 입니다.

예시: [`sample-chart-panel.md`](skills/report-design/examples/sample-chart-panel.md) → [`sample-chart-panel-a4.pdf`](docs/samples/sample-chart-panel-a4.pdf)(2쪽), SVG는 [`examples/figures/`](skills/report-design/examples/figures/).

### 자주 쓰는 블록

| 이렇게 쓰면 | 이렇게 나옵니다 |
|---|---|
| ```` ```diagram steps ```` 등 | 벡터 다이어그램 13종: 기본 5종 `steps`(단계 흐름), `boundary`(경계·영역), `pipeline`(처리 파이프라인), `layers`(계층 구조), `cycle`(순환 구조)과 확장 8종 `timeline`, `gantt`, `quadrant`, `compare`, `tree`, `funnel`, `pyramid`, `venn` |
| ```` ```diagram matrix ```` | 행 × 상태 열 표(칩). 칸 오른쪽 아래 참조 표기가 칩과 가까우면(1.2글자 미만) 칩 아래 줄로 내려가 겹치지 않습니다 |
| ```` ```columns 2 ```` / ```` ```columns 3 ```` | 2단·3단 카드. 칸은 `\|\|\|`로 나눕니다. 슬라이드에서는 `columns 2 4/6`(10칼럼 그리드의 4칸+6칸) 또는 `columns 2 2:3`으로 폭을 정하고, `bare`/`bare=all`로 칸 테두리·배경(칼럼 박스)만 없앱니다. 그림의 회색 프레임은 A4처럼 그대로이고, 프레임까지 없애려면 `frame=none`을 더합니다(그림은 크롭 없이 칸 높이에 맞춰 커집니다) |
| ```` ```grid 2x2 ```` | 4분할 카드 |
| ```` ```metrics ```` | 큰 숫자로 보여 주는 핵심 지표 3칸 |
| `> [!decision] 제목` | 남색 결정문 배지 |
| `> [!hypothesis] 제목` | 가설 박스 |
| `> [!important] 제목` 또는 `> 인용` | 왼쪽 강조선이 있는 콜아웃 |
| `- [ ] 할 일` / `- [x] 완료` | 2열 체크리스트 |
| Markdown 표 | 남색 머리글 표. 열 너비는 내용 길이에 맞춰 자동으로 나눕니다 |
| ```` ```diagram bar ```` / ```` ```diagram dot ```` | 테마 색으로 그리는 막대 차트(음수면 양방향, `series:`로 누적)와 기간 비교 점 차트. 값은 막대·점 옆에 직접 적힙니다 |
| ```` ```diagram flow ```` / `dotgrid` / `share` / `upset` | 조사 보고서용 차트(v0.12.0): 수집→집계 흐름도, 점 하나가 한 건인 그림, 100% 구성비 막대, 겹침 조합. 합계가 안 맞으면 렌더를 멈춥니다. `basis:`·`asof:`·`source:`·`check:`·`note:`를 쓰면 차트 아래에 모수·시점·출처·확인·주의가 붙습니다(`bar`·`line` 등에도 사용 가능) |
| ```` ```diagram line ```` | 분기·월 같은 순서형 x 축의 선 차트(1~4계열). 선 모양·표식으로 계열을 구분하고 끝 값을 직접 적습니다 |
| `![설명](image.png)` 또는 `![설명](image.svg)` | 이미지와 캡션. SVG는 벡터 그대로 들어가며, SVG 안의 글자는 테마 글꼴(굵은 글자는 굵은 글꼴)로 바뀌어 한글이 나옵니다 |

다이어그램 예시입니다. 줄마다 `번호 | 제목 | 설명`을 쓰고, 강조하고 싶은 노드 끝에 `*`를 붙입니다(다이어그램당 최대 2개).

````markdown
```diagram cycle
eyebrow: IMPROVEMENT LOOP · 순환 개선 구조
center: 지속 자산화
- 01 | 자율 실행 | 개별 업무 맥락 적용
- 02 | 방법 공유 | 해결 절차 기록 *
- 03 | 공용 승격 | 팀 규약으로 표준화
- 04 | 기여 인정 | 조직 역량으로 축적
```
````

다섯 가지 다이어그램의 전체 문법은 [diagram-grammar.md](skills/report-design/references/diagram-grammar.md)에 있습니다.

---

## 디자인 바꾸기

디자인은 두 파일로 나뉘어 있습니다. 색만 바꾸고 싶을 때 레이아웃이 깨지지 않도록 일부러 분리했습니다.

| 파일 | 정하는 것 | 바꿔도 되나요? |
|---|---|---|
| `assets/layout/document.ttl`, `slide.ttl` | 쪽 크기, 여백, 글자 크기와 줄 간격, 카드가 늘어나는 한도 | 고정값입니다. 모든 문서가 같은 규칙을 따르도록 두는 것을 권합니다 |
| `assets/theme/editorial.ttl`, `corporate.ttl` | 글꼴 종류, 문서와 다이어그램 색상 | 자유롭게 바꾸거나 새로 만들 수 있습니다 |

- 테마는 `--theme corporate`처럼 이름으로 고르거나, `--theme ./my-theme.ttl`처럼 직접 만든 파일 경로를 넘깁니다.
- 테마 파일에 글자 크기를 넣거나 글자와 배경의 대비가 너무 낮으면(WCAG 기준) 렌더링 전에 알려 줍니다.
- 테마 작성법과 바로 복사해 쓸 수 있는 프리셋은 [theme-customization.md](skills/report-design/references/theme-customization.md)에 있습니다.

참고로 기본 글자 크기는 다음과 같습니다.

- A4: 제목 20.5pt › H2 13.5pt › H3 10.5pt › H4 9.5pt › 본문 8.9pt
- 슬라이드: 표지 40pt › 헤드라인 20.5pt › 소제목 12.5pt › 리드 12pt › 본문 10.5pt

---

## 실행 옵션

| 옵션 | 설명 | 기본값 |
|---|---|---|
| `--input`, `-i` | 변환할 Markdown 파일 | (필수) |
| `--output`, `-o` | 만들 PDF 경로 | (필수) |
| `--layout` | `document`(A4) 또는 `slide`(16:9), 또는 레이아웃 `.ttl` 경로 | `document` |
| `--theme` | `editorial` 또는 `corporate`, 또는 테마 `.ttl` 경로 | `editorial` |
| `--font-dir` | Noto Sans KR 글꼴이 있는 폴더 | `~/Library/Fonts` |
| `--export-png-dir` | 쪽마다 PNG를 저장할 폴더 (`pdftoppm` 필요) | 없음 |
| `--png-dpi` | PNG 해상도. 144이면 슬라이드가 정확히 `1920×1080` | `144` |
| `--section-break` | `fit`: 넘칠 섹션만 새 쪽, `h2`: 첫 섹션 뒤 `#`/`##`마다 새 쪽, `h3`: `###`에서도 새 쪽 (A4 문서만, frontmatter `section_break`보다 우선) | `off` |
| `--expect-pages` | 기대하는 쪽 수. 다르면 PDF를 지우고 오류를 냅니다 | 없음 |

## 문제가 생기면

| 메시지 | 원인과 해결 |
|---|---|
| `Missing Korean fonts: ...` | 글꼴 파일을 찾지 못했습니다. 세 파일 위치를 확인하고 `--font-dir`로 폴더를 알려 주세요 |
| `Document heading hierarchy violated ...` | A4 문서에서 제목 단계를 건너뛰었습니다. `##` 다음에는 `###`을 씁니다 |
| `Document mode allows at most one H1 title ...` | A4 문서에 `#`이 두 번 이상 있습니다. 두 번째부터는 `##`으로 바꿔 주세요 |
| `Slide N is missing a headline ...` / `Slide N has ... headlines` | 슬라이드마다 `#` 또는 `##` 헤드라인이 정확히 하나 있어야 합니다 |
| `at most 2 focal accent nodes ...` | 다이어그램 강조(`*`)는 2개까지만 쓸 수 있습니다 |
| `Expected N pages, got M.` | `--expect-pages`와 실제 쪽 수가 다릅니다. 내용이 늘었는지 확인해 주세요 |
| PNG가 생기지 않음 | `pdftoppm`(poppler)이 필요합니다. macOS는 `brew install poppler` |
| `reportlab requires 3.10+` | Python 3.9 이하로 실행했습니다. `bash skills/report-design/scripts/setup_venv.sh`로 3.10 이상 가상환경을 만들어 쓰세요 |
| `Python 3.10 이상을 찾지 못했습니다` | `setup_venv.sh`가 맞는 Python을 못 찾았습니다. uv를 설치하거나 `PYTHON=/path/to/python3.10+`로 지정하세요 |

---

## 더 읽을거리

| 문서 | 내용 |
|---|---|
| [markdown-guide.md](skills/report-design/references/markdown-guide.md) | Markdown 문법 전체와 레이아웃·테마 규칙 |
| [diagram-grammar.md](skills/report-design/references/diagram-grammar.md) | 다이어그램 13종과 차트 3종(`bar`, `dot`, `line`)의 문법, A4·슬라이드별 개수 상한 |
| [diagram-catalog.md](skills/report-design/references/diagram-catalog.md) | 표와 다이어그램 중 무엇을 쓸지 고르는 기준, 바로 쓰는 예시 12종 |
| [slide-patterns.md](skills/report-design/references/slide-patterns.md) | 발표 슬라이드 구성 패턴 6가지 |
| [theme-customization.md](skills/report-design/references/theme-customization.md) | 색상 테마 만들기와 대비 규칙 |
| [dds-integration.md](skills/report-design/references/dds-integration.md) | `document-design-system`(DDS) 주석과 Obsidian 문법 연동 |

예시 Markdown은 [`skills/report-design/examples/`](skills/report-design/examples/)에 있습니다. 모두 가상 데이터입니다.

- `sample-academic.md`: A4 3쪽 Academic 2단 논문형 (전체 폭 제목·개요, 연속 2단 본문, 수식·표·차트, `--layout academic`)
- `sample-chart-panel.md`: A4 2쪽 `diagram svgchart` (SVG Plot 3종을 공통 패널에, 네이티브 `bar`·`quadrant`와 나란히, `--layout academic`)
- `sample-math.md`, `sample-math-edge.md`: `$$` 수식 블록 기본·경계 사례
- `sample-handbook.md`: A4 3쪽 종합 핸드북 (다이어그램 5종, 표, 체크리스트, 결정문)
- `sample-architecture-rfc.md`: A4 2쪽 기술 제안서 (`corporate` 테마, 3단·2×2 카드)
- `sample-weekly-brief.md`: A4 1쪽 주간 브리프 (지표, 단계 흐름, 순환 구조)
- `sample-charts.md`: 네이티브 차트 `bar`(단순·양방향·누적)와 `dot`(기간 비교), `line`(분기별 추이), A4·16:9 겸용
- `sample-survey.md`: 조사 보고서 차트 `flow`·`dotgrid`·`share`·`upset`과 근거 표시, A4·16:9 겸용
- `sample-slides.md`: 16:9 6장 발표 자료 (표지, 리드 문단, 2단·3단·2×2, 파이프라인)
- `sample-landscape-table.md`: A4 가로 2쪽 표 문서 (9열 비교표 세로 병합, 같은 머리글 표 2개 칼럼 폭 정렬)
- `sample-process.md`: A4 2쪽 `process` 다이어그램 (담당 조직 lane, 데이터 칩, 검수 게이트, 개념 참조 `~이름`)
- `sample-process-slides.md`: 16:9 3장 `process` 발표 자료 (표지, 레인 3개·단계 7개 `process` 다이어그램, 개념 참조 구조도)
- `sample-landscape-diagrams.md`: A4 가로 3쪽 다이어그램 문서 (`process`, `architecture`, `compare`, `timeline`, `gantt`를 쪽마다 제목과 함께 배치)
- `sample-label-scale.md`, `sample-label-scale-slides.md`: 다이어그램 라벨 배율(```` ```diagram tree label=85% ````) 100%·85%·70% 비교 가상 예시. 글자가 줄면 상자도 다시 계산되고, 4.0pt 아래로는 내려가지 않습니다(v0.9.9부터 모든 다이어그램이 70%까지 가능하고, 넘쳐서 맞춘 그림은 그 배율이 곱해지고 4pt 하한은 같음, 오류가 가능한 최소값을 알려 줌)
- `sample-leader.md`, `sample-leader-slides.md`: 목차·그림 목록 점선 리더(`- 이름 {page=12}`)와 표 열 정렬(`|---:|`, `|:---:|`) 가상 예시. A4·가로·16:9, `columns 3` 칸 안 동작 포함
- `sample-landscape-matrix.md`: A4 가로 1쪽 `matrix` 문서 (가상 요청 유형 12행 × 주문 단계 5열, 값별 색 칩·참조 표기·범례, [샘플 PDF](docs/samples/sample-landscape-matrix-a4.pdf))
- `sample-concepts.md` + `sample-concepts.ttl`: A4 1쪽, 개념 TTL을 `concepts:`로 가리켜 `~이름` 노드에 라벨과 색 지정
- `sample-architecture-schema.md`: A4 2쪽 구조도(`architecture`)·스키마(`schema`) 예시와 `~종류` 표식 범례
- `sample-columns-grid.md`: 슬라이드 `columns 2 4/6 bare=all`(10칼럼 그리드, 칼럼 박스 없음·그림 프레임 유지, 칸 높이에 맞춘 그림) 가상 샘플 5장과 `frame=none`·긴 노드 글 샘플
- `sample-diagrams-extended.md`: 확장 네이티브 다이어그램 8종(`timeline`·`gantt`·`quadrant`·`compare`·`tree`·`funnel`·`pyramid`·`venn`), A4 4쪽과 16:9 9장

## 디자인 원칙

다이어그램은 [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design)의 에디토리얼 원칙을 따릅니다.

- 그림자와 그라데이션 없이 평평한 선과 면으로만 구조를 보여 줍니다. 노드 카드도 기본은 그림자 없이 테두리만 그리고(v0.9.5), 꼭 필요하면 ```` ```diagram tree shadow=on ````처럼 다이어그램마다 옅은 그림자를 켤 수 있습니다(SVG 다이어그램 process·matrix·architecture·schema 제외).
- 다이어그램 글자는 레이아웃 본문 크기에서 정합니다(v0.9.9, 16:9는 v0.9.7부터). 노드 제목과 그룹 라벨은 본문(A4 8.9pt, 16:9 10.5pt), 부제와 연결선 라벨은 small(A4 7.6pt, 16:9 9pt), 캡션은 small의 8/9이고, 네이티브와 SVG, process와 matrix까지 같습니다. 이 크기가 최대이고, 그림이 쪽이나 칸을 벗어날 때만 줄입니다. 칸에 맞출 때 글자를 키우지 않고 간격만 늘립니다. SVG 그림(architecture·schema·process·matrix)이 높이·줄 수·상자 폭 한도를 넘으면, 넘친 치수로 들어갈 배율(가용/필요)을 계산해 다시 그리고 다시 재서 확인합니다(최대 3회, v0.9.10). 가장 작은 글자가 4pt에 닿아도 안 들어갈 때만 오류이고, 필요한 배율과 대안을 알려 줍니다. A4 SVG 그림이 제목과 떨어질 상황이면 들어가는 비율만큼 줄입니다.
- 목록 항목이 길어 줄이 바뀌면 둘째 줄부터 첫 글자 위치에서 시작합니다(hanging indent, v0.9.7). 번호는 오른쪽에 맞춰 `9.`와 `10.`의 본문 시작이 같습니다.
- 강조색은 다이어그램마다 핵심 노드 1~2개에만 씁니다.
- 외부 그림 없이 ReportLab 벡터와 Noto Sans KR로 직접 그려서, 인쇄해도 화면에서 봐도 선명합니다.

## 라이선스

MIT
