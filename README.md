# report-design

**Markdown(`.md`) 문서를 기준 입력**으로 삼고, **`layout/*.ttl` (고정 레이아웃·타이포그래피)** 과 **`theme/*.ttl` (폰트·컬러)** 을 직교 분리해 **한국어 A4 문서·강의교재·브리프**와 **16:9 발표 슬라이드 PDF(`1920×1080` PNG 출력 지원)**를 생성하는 Agent Skill입니다.

```text
DDS (.ttl) ─▶ render.py ─▶ Markdown (.md) [또는 일반 Obsidian .md]
                                │
                                ▼ scripts/render_md.py + layout/*.ttl + theme/*.ttl
                A4 PDF / 16:9 슬라이드 PDF (+ 1920×1080 PNG) + 5종 벡터 다이어그램
```

## 출력 미리보기 (Output Showcase)

가상 데이터 마크다운([sample-handbook.md](skills/report-design/examples/sample-handbook.md), [sample-slides.md](skills/report-design/examples/sample-slides.md))을 `editorial.ttl` 테마로 렌더링한 결과입니다.

### A4 문서 (`--layout document`, [PDF 다운로드](docs/samples/sample-handbook-a4.pdf))

| Page 1 · Cover / Steps / Table / DDS Decision | Page 2 · Boundary / Handoff / H2→H4 / Checklist | Page 3 · Metrics / Pipeline / Layers / Cycle |
| :---: | :---: | :---: |
| ![A4 Page 1](docs/samples/sample-handbook-a4-1.png) | ![A4 Page 2](docs/samples/sample-handbook-a4-2.png) | ![A4 Page 3](docs/samples/sample-handbook-a4-3.png) |

### 16:9 슬라이드 (`--layout slide`, [PDF 다운로드](docs/samples/sample-slides-16x9.pdf) · `1920×1080` PNG)

| Slide 1 · Cover + Org Loop | Slide 2 · Boundary + Callout |
| :---: | :---: |
| ![Slide 1](docs/samples/sample-slides-16x9-1.png) | ![Slide 2](docs/samples/sample-slides-16x9-2.png) |

| Slide 3 · 5-Stage Pipeline + Decision | Slide 4 · 4-Node Improvement Cycle |
| :---: | :---: |
| ![Slide 3](docs/samples/sample-slides-16x9-3.png) | ![Slide 4](docs/samples/sample-slides-16x9-4.png) |

## 주요 기능 (`v0.3.0`)

- **직교 `{layout, theme}.ttl` 정본**:
  - `assets/layout/document.ttl` (고정): A4 캔버스·여백 + 계층형 Heading 타이포(`H1 20.5pt > H2 13.5pt > H3 10.5pt > H4 9.5pt > Body 8.9pt > Small 7.6pt`), `H1` 최대 1회 및 계층 건너뜀(`H1 → H3` 등) 자동 차단
  - `assets/layout/slide.ttl` (고정): 16:9 캔버스·여백 + 슬라이드별 Headline 타이포(`Cover 28pt > SlideHeadline 20.5pt > Subhead 12.5pt`), `---`로 구분된 모든 슬라이드에 헤드라인 1개 필수 강제
  - `assets/theme/{editorial,corporate}.ttl` (커스터마이징): `rd:fontFamily`와 문서·다이어그램 컬러 팔레트만 선언 (`scripts/ttl_loader.py`가 WCAG 대비비 검증 및 테마 내 타이포 혼입 차단)
- **Markdown 직접 렌더링 + DDS 호환 (`scripts/render_md.py`)**:
  - 일반 Markdown, Obsidian 콜아웃(`> [!decision|hypothesis|important]`)·위키링크·`- [ ]` 체크리스트, 자동 비율 표, `---` 페이지/슬라이드 구분 지원
  - `document-design-system`(DDS)의 `<!-- dds {"semantic": [...]} -->` 주석을 숨김 처리하면서 `Decision`→결정문 배지, `Assumption`/`Claim`→가설 박스, `Policy`/`Constraint`/`Risk`/`Rationale`→콜아웃으로 자동 승격
- **에디토리얼 벡터 다이어그램 5종 (` ```diagram <variant> `)** 및 **지표 카드(` ```metrics `)**:
  - [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) 스타일: `steps`, `boundary`, `pipeline`, `layers`, `cycle` (다이어그램당 강조 노드 `*` 최대 2개 한도 검증)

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

자세한 문법과 계약은 [SKILL.md](skills/report-design/SKILL.md), [markdown-guide.md](skills/report-design/references/markdown-guide.md), [diagram-grammar.md](skills/report-design/references/diagram-grammar.md)를 참고하세요.

## 라이선스

MIT
