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

---

## 7. A4 `process` 다이어그램 (`--layout document`, `editorial.ttl`, [PDF 다운로드](samples/sample-process-a4.pdf))

- ```` ```diagram process ````: 담당 조직을 가로 줄(lane)로, 단계를 열로 놓고 데이터 칩(DB·LS·FL·TB)과 검수 게이트를 함께 그립니다. 연결은 순차 전달, 핵심 전달, 실행 트리거 세 종류로 구분합니다.
- 2쪽의 개념 참조 절은 노드 끝의 `~Customer`·`~AiAgent`·`~HumanAgent`로 라벨과 색을 가져옵니다. 원본: `skills/report-design/examples/sample-process.md`

| Page 1 · 담당 조직 3개 lane + 데이터 칩 + 게이트 | Page 2 · 개념 참조로 칠한 상담 처리 |
| :---: | :---: |
| ![Process Page 1](samples/sample-process-a4-1.png) | ![Process Page 2](samples/sample-process-a4-2.png) |

### 7-2. 16:9 `process` 발표 슬라이드 (`--layout slide`, [PDF 다운로드](samples/sample-process-16x9.pdf))

- 표지 1장, 레인 3개와 단계 7개의 `process` 다이어그램 1장, 개념 참조(`~Customer`·`~AiAgent`·`~HumanAgent`) 구조도 1장으로 구성한 3장짜리 발표 샘플입니다. 원본: `skills/report-design/examples/sample-process-slides.md`

| Slide 1 · 표지 | Slide 2 · Process (레인 3개 · 단계 7개) |
| :---: | :---: |
| ![Process Slide 1](samples/sample-process-16x9-1.png) | ![Process Slide 2](samples/sample-process-16x9-2.png) |

| Slide 3 · 개념 참조 구조도 |
| :---: |
| ![Process Slide 3](samples/sample-process-16x9-3.png) |

---

## 8. 개념으로 색 지정하기 (`--layout document`, `concepts:` 개념 TTL, [PDF 다운로드](samples/sample-concepts-a4.pdf))

- 문서 머리의 `concepts:` 줄이 가리키는 TTL(`sample-concepts.ttl`)에 프로젝트 개념을 두면, 노드 끝의 `~이름`이 라벨과 색을 가져옵니다. 파일에 없는 이름은 스킬에 내장된 개념에서 찾고, 범례에는 그림에서 쓴 개념만 나옵니다.
- 원본: `skills/report-design/examples/sample-concepts.md`, `skills/report-design/examples/sample-concepts.ttl`

| A4 Page 1 · 개념 참조 흐름 + 범례 |
| :---: |
| ![Concepts A4 Page 1](samples/sample-concepts-a4-1.png) |

---

## 9. 구조도·스키마와 종류 표식 (`diagram architecture`, `diagram schema`, `--layout document`, [PDF 다운로드](samples/sample-architecture-schema-a4.pdf))

- ```` ```diagram architecture ````: 영역(경계)과 연결선을 본문 글자 크기로 그립니다. 강조 영역은 하나만 씁니다.
- ```` ```diagram schema ````: 테이블 카드에 열과 키(PK·FK·UQ·NN), 참조선, 삭제 전파 표시를 그립니다.
- 노드 줄 끝의 `~종류`와 `kinds:` 선언은 그림 아래에 범례를 자동으로 붙입니다. 2쪽 절에서 대화 흐름과 함께 보여 줍니다. 원본: `skills/report-design/examples/sample-architecture-schema.md`

| Page 1 · 현재 구조(architecture) + 데이터 구조(schema) | Page 2 · 종류 표식과 범례 |
| :---: | :---: |
| ![Architecture Page 1](samples/sample-architecture-schema-a4-1.png) | ![Architecture Page 2](samples/sample-architecture-schema-a4-2.png) |

---

## 10. 확장 네이티브 다이어그램 8종 (A4 [PDF](samples/sample-diagrams-extended-a4.pdf), 16:9 [PDF](samples/sample-diagrams-extended-16x9.pdf))

- `timeline`, `gantt`, `quadrant`, `compare`, `tree`, `funnel`, `pyramid`, `venn` 여덟 가지를 한 문서에 모았습니다. A4는 절 순서대로 쪽을 나누고, 16:9는 한 장에 그림 하나씩 놓습니다.
- 그림 데이터는 모두 가상의 조직과 일정입니다. 원본: `skills/report-design/examples/sample-diagrams-extended.md`

| A4 Page 1 · Timeline + Gantt + Quadrant | A4 Page 2 · Compare + Tree |
| :---: | :---: |
| ![Extended A4 Page 1](samples/sample-diagrams-extended-a4-1.png) | ![Extended A4 Page 2](samples/sample-diagrams-extended-a4-2.png) |

| A4 Page 3 · Funnel + Pyramid | A4 Page 4 · Venn |
| :---: | :---: |
| ![Extended A4 Page 3](samples/sample-diagrams-extended-a4-3.png) | ![Extended A4 Page 4](samples/sample-diagrams-extended-a4-4.png) |

| 16:9 Slide 2 · Timeline | 16:9 Slide 3 · Gantt |
| :---: | :---: |
| ![Slide 2](samples/sample-diagrams-extended-16x9-2.png) | ![Slide 3](samples/sample-diagrams-extended-16x9-3.png) |

| 16:9 Slide 4 · Quadrant | 16:9 Slide 5 · Compare |
| :---: | :---: |
| ![Slide 4](samples/sample-diagrams-extended-16x9-4.png) | ![Slide 5](samples/sample-diagrams-extended-16x9-5.png) |

| 16:9 Slide 6 · Tree | 16:9 Slide 7 · Funnel |
| :---: | :---: |
| ![Slide 6](samples/sample-diagrams-extended-16x9-6.png) | ![Slide 7](samples/sample-diagrams-extended-16x9-7.png) |

| 16:9 Slide 8 · Pyramid | 16:9 Slide 9 · Venn |
| :---: | :---: |
| ![Slide 8](samples/sample-diagrams-extended-16x9-8.png) | ![Slide 9](samples/sample-diagrams-extended-16x9-9.png) |

---

## 11. 가로 A4 다이어그램 (`--layout landscape`, [PDF 다운로드](samples/sample-landscape-diagrams-a4.pdf))

- 가로 A4 한 쪽에 넓은 그림을 하나 또는 둘씩 놓습니다. 각 쪽에서 제목, 설명, 그림이 함께 보이도록 쪽 나눔을 맞췄습니다(`<!-- pagebreak -->`). 원본: `skills/report-design/examples/sample-landscape-diagrams.md`
- 1쪽은 레인 3개·단계 8개 `process`, 2쪽은 개념 참조 `architecture`와 `compare`, 3쪽은 `timeline`과 `gantt`입니다.

| Page 1 · Process (레인 3개 · 단계 8개) |
| :---: |
| ![Landscape Diagrams Page 1](samples/sample-landscape-diagrams-a4-1.png) |

| Page 2 · Architecture (개념 참조) + Compare |
| :---: |
| ![Landscape Diagrams Page 2](samples/sample-landscape-diagrams-a4-2.png) |

| Page 3 · Timeline + Gantt |
| :---: |
| ![Landscape Diagrams Page 3](samples/sample-landscape-diagrams-a4-3.png) |

---

## 12. 가로 A4 행렬 (`matrix`, `--layout landscape`, [PDF 다운로드](samples/sample-landscape-matrix-a4.pdf))

- 행은 항목(이름 + 점 구분 식별자), 열은 상태, 칸은 값 칩입니다. 칩 색은 `values:`에서 값마다 정하고, 범례에는 쓴 값만 칸 수와 함께 나옵니다. 원본: `skills/report-design/examples/sample-landscape-matrix.md`(가상 데이터)

| Matrix (12행 × 5열) |
| :---: |
| ![Landscape Matrix](samples/sample-landscape-matrix-a4-1.png) |

---

## 13. A4 Academic 2단 (`--layout academic`, `editorial.ttl`, [PDF 다운로드](samples/sample-academic-a4.pdf))

- 제목 블록과 개요(`## 개요`)만 전체 폭이고, 본문 전체가 하나의 연속 2단 흐름(왼쪽 → 오른쪽 → 다음 쪽)입니다. 수식·5행 이하 표는 쪼개지지 않고, 긴 표는 머리글을 반복하며 행 단위로 나뉩니다. 마지막 쪽만 단 높이를 맞춥니다.
- 원본: `skills/report-design/examples/sample-academic.md`

| 1쪽 · 전체 폭 개요 + 2단 본문 | 2쪽 · 수식·표·도식 | 3쪽 · 마지막 쪽 균형 |
| :---: | :---: | :---: |
| ![Academic 1](samples/sample-academic-a4-1.png) | ![Academic 2](samples/sample-academic-a4-2.png) | ![Academic 3](samples/sample-academic-a4-3.png) |

---

## 14. 벡터 차트 패널 `diagram svgchart` (`--layout academic`, [PDF 다운로드](samples/sample-chart-panel-a4.pdf))

- SVG Plot 3종(보정 영역, 스텝·선 혼합, 신뢰도 다이어그램)이 네이티브 `quadrant`·`bar`와 같은 공통 패널에 담깁니다. 캡션에는 데이터 성격(`개념도`·`가상 데이터`·`실측`)이 붙고, 실측 ECE는 네이티브 `bar`로 그립니다.
- 원본: `skills/report-design/examples/sample-chart-panel.md`, SVG: `skills/report-design/examples/figures/`

| 1쪽 · 개념도 3종 + 사분면 + 실측 ECE | 2쪽 |
| :---: | :---: |
| ![Chart panel 1](samples/sample-chart-panel-a4-1.png) | ![Chart panel 2](samples/sample-chart-panel-a4-2.png) |

---

## 15. 수식 블록 (`$$ … $$`, [PDF 다운로드](samples/sample-math-a4.pdf))

- 단독 `$$` 줄로 쓴 디스플레이 수식이 벡터로 그려집니다. 경계 사례는 [`sample-math-edge-a4.pdf`](samples/sample-math-edge-a4.pdf)입니다.
- 원본: `skills/report-design/examples/sample-math.md`, `sample-math-edge.md`

| 수식 블록 |
| :---: |
| ![Math](samples/sample-math-a4-1.png) |
