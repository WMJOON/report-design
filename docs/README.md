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

## 6. 확장 다이어그램 8종 16:9 (`--layout slide`, `editorial.ttl`, [PDF 다운로드](samples/sample-diagrams-16x9.pdf))

- 예시 `examples/sample-diagrams-extended.md`: timeline, gantt, quadrant, compare, tree, funnel, pyramid, venn을 한 장에 하나씩 둡니다. 각 다이어그램의 강조 항목(`*`)은 테마 강조색으로 그립니다.

| Slide 1 · 표지 | Slide 2 · `timeline` | Slide 3 · `gantt` |
| :---: | :---: | :---: |
| ![Diagrams 1](samples/sample-diagrams-16x9-1.png) | ![Diagrams 2](samples/sample-diagrams-16x9-2.png) | ![Diagrams 3](samples/sample-diagrams-16x9-3.png) |
| **Slide 4 · `quadrant`** | **Slide 5 · `compare`** | **Slide 6 · `tree`** |
| ![Diagrams 4](samples/sample-diagrams-16x9-4.png) | ![Diagrams 5](samples/sample-diagrams-16x9-5.png) | ![Diagrams 6](samples/sample-diagrams-16x9-6.png) |
| **Slide 7 · `funnel`** | **Slide 8 · `pyramid`** | **Slide 9 · `venn`** |
| ![Diagrams 7](samples/sample-diagrams-16x9-7.png) | ![Diagrams 8](samples/sample-diagrams-16x9-8.png) | ![Diagrams 9](samples/sample-diagrams-16x9-9.png) |

---

## 7. 확장 다이어그램 8종 A4 (`--layout document`, `corporate.ttl`, [PDF 다운로드](samples/sample-diagrams-a4-corporate.pdf))

- 같은 원문을 A4 세로와 `corporate` 테마로 렌더링했습니다. 슬라이드 구분선은 문서에서 절 구분으로 바뀌고, venn 범례는 그림 아래로 내려갑니다.

| Page 1 · timeline + gantt + quadrant | Page 2 · compare + tree + funnel | Page 3 · pyramid + venn |
| :---: | :---: | :---: |
| ![Diagrams A4 1](samples/sample-diagrams-a4-corporate-1.png) | ![Diagrams A4 2](samples/sample-diagrams-a4-corporate-2.png) | ![Diagrams A4 3](samples/sample-diagrams-a4-corporate-3.png) |

---

## 8. 16:9 슬라이드 `corporate` 테마 (`--layout slide --theme corporate`, [PDF 다운로드](samples/sample-slides-16x9-corporate.pdf))

- 1번 샘플과 같은 원문(`examples/sample-slides.md`)을 `corporate` 테마로 렌더링했습니다. 테마는 글꼴과 색만 바꾸고 배치와 글자 크기는 그대로입니다.

| Slide 1 · 표지 | Slide 2 · `steps` | Slide 3 · `columns 2` + `cycle` |
| :---: | :---: | :---: |
| ![Corporate 1](samples/sample-slides-16x9-corporate-1.png) | ![Corporate 2](samples/sample-slides-16x9-corporate-2.png) | ![Corporate 3](samples/sample-slides-16x9-corporate-3.png) |
| **Slide 4 · `columns 3`** | **Slide 5 · `grid 2x2`** | **Slide 6 · `pipeline`** |
| ![Corporate 4](samples/sample-slides-16x9-corporate-4.png) | ![Corporate 5](samples/sample-slides-16x9-corporate-5.png) | ![Corporate 6](samples/sample-slides-16x9-corporate-6.png) |
