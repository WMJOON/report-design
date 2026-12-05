# Output Showcase (`docs/`)

가상 데이터 마크다운 예시(`skills/report-design/examples/*.md`)를 `report-design`으로 렌더링한 실제 출력물 모음입니다.

---

## 1. 16:9 발표 슬라이드 (`--layout slide`, [PDF 다운로드](samples/sample-slides-16x9.pdf))

- **40pt 전용 표지(Slide 1)** + **고정 리딩 라인(Reading Line)** 이 적용된 본문 슬라이드(Slide 2~6)
- 본문+다이어그램 혼합, **2분할(`columns 2`)**, **3분할(`columns 3`)**, **4분할(`grid 2x2`)** 레이아웃 포함 (`1920×1080` Full HD PNG)

| Slide 1 · 40pt Dedicated Cover | Slide 2 · Prose + Org Loop (`steps`) |
| :---: | :---: |
| ![Slide 1](samples/sample-slides-16x9-1.png) | ![Slide 2](samples/sample-slides-16x9-2.png) |

| Slide 3 · 2-Column (`cycle` + Prose/Callout) | Slide 4 · 3-Column Strategy + Decision |
| :---: | :---: |
| ![Slide 3](samples/sample-slides-16x9-3.png) | ![Slide 4](samples/sample-slides-16x9-4.png) |

| Slide 5 · 4-Split (`grid 2x2`) | Slide 6 · 5-Stage Pipeline + Note |
| :---: | :---: |
| ![Slide 5](samples/sample-slides-16x9-5.png) | ![Slide 6](samples/sample-slides-16x9-6.png) |

---

## 2. A4 종합 핸드북 (`--layout document`, `editorial.ttl`, [PDF 다운로드](samples/sample-handbook-a4.pdf))

| Page 1 · Cover / Steps / Table / DDS Decision | Page 2 · Boundary / Handoff / H2→H4 / Checklist | Page 3 · Metrics / Pipeline / Layers / Cycle |
| :---: | :---: | :---: |
| ![A4 Page 1](samples/sample-handbook-a4-1.png) | ![A4 Page 2](samples/sample-handbook-a4-2.png) | ![A4 Page 3](samples/sample-handbook-a4-3.png) |

---

## 3. A4 기술 아키텍처 RFC (`--layout document`, `corporate.ttl`, [PDF 다운로드](samples/sample-architecture-rfc-a4.pdf))

| Page 1 · DDS Decision + Boundary + Layers | Page 2 · Pipeline + Risk + Table + 3-Column + 2×2 Grid |
| :---: | :---: |
| ![RFC Page 1](samples/sample-architecture-rfc-a4-1.png) | ![RFC Page 2](samples/sample-architecture-rfc-a4-2.png) |

---

## 4. A4 주간 운영 브리프 (`--layout document`, `editorial.ttl`, [PDF 다운로드](samples/sample-weekly-brief-a4.pdf))

| Page 1 · Metrics + Callout + Steps + Cycle + Checklist |
| :---: |
| ![Brief Page 1](samples/sample-weekly-brief-a4-1.png) |

---

## 5. A4 가로 표 샘플 (`--layout landscape`, `--table-merge auto --table-align section --table-grid 12`, [PDF 다운로드](samples/sample-landscape-a4.pdf))

- 9열 비교표의 앞 열 빈 칸이 위 칸과 세로로 합쳐지고(`--table-merge auto`), 같은 절의 머리글이 같은 두 표가 칼럼 폭을 맞춥니다(`--table-align section`). 칼럼 선은 12칸 격자에 맞춥니다(`--table-grid 12`).

| Page 1 · 9열 비교표 + 세로 병합 | Page 2 · 같은 머리글 표 2개 칼럼 폭 정렬 |
| :---: | :---: |
| ![Landscape Page 1](samples/sample-landscape-a4-1.png) | ![Landscape Page 2](samples/sample-landscape-a4-2.png) |

---

## 6. 네이티브 차트 `bar` · `dot` · `line` (A4 [PDF](samples/sample-charts-a4.pdf), 16:9 [PDF](samples/sample-charts-16x9.pdf))

- ```` ```diagram bar ````: 단순 막대(강조 `*` 막대만 강조색), 음수가 있으면 양방향, `series:`로 2~3개 성분을 쌓고 `total:`로 순합계 점을 찍습니다.
- ```` ```diagram dot ````: 항목마다 2~4개 시점의 값을 한 축에 놓습니다(빈 원 = 첫 시점, 채운 점 = 마지막 시점).
- ```` ```diagram line ````: 분기·월처럼 순서가 있는 x 축 위에 1~4개 계열을 선으로 그립니다. 계열은 색과 함께 선 모양·표식으로 구분하고, 끝 값은 선 오른쪽에 적습니다.
- 색은 테마 TTL의 주색·강조색·보조색만 쓰고, 글꼴도 본문과 같습니다. 원본: `skills/report-design/examples/sample-charts.md`

| A4 Page 1 · Simple + Diverging bar | A4 Page 2 · Stacked bar + Dot |
| :---: | :---: |
| ![Charts A4 Page 1](samples/sample-charts-a4-1.png) | ![Charts A4 Page 2](samples/sample-charts-a4-2.png) |

| Slide 4 · Stacked bar + 순증감 점 | Slide 5 · Dot (2097 → 2099) |
| :---: | :---: |
| ![Charts Slide 4](samples/sample-charts-16x9-4.png) | ![Charts Slide 5](samples/sample-charts-16x9-5.png) |

| A4 Page 3 · Line (3계열 + 1계열) | Slide 6 · Line (분기별 이익률) |
| :---: | :---: |
| ![Charts A4 Page 3](samples/sample-charts-a4-3.png) | ![Charts Slide 6](samples/sample-charts-16x9-6.png) |
