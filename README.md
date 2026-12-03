# report-design

**Markdown(`.md`) 문서를 기준 입력**으로 삼고, **Turtle(`.ttl`) 디자인 스킨**과 [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) 스타일의 네이티브 벡터 다이어그램을 결합해 **한국어 A4 문서·강의교재·브리프**와 **16:9 발표 슬라이드 PDF(`1920×1080` PNG 출력 지원)**를 생성하는 Agent Skill입니다.

```text
DDS (.ttl) ─▶ render.py ─▶ Markdown (.md) [또는 일반 Obsidian .md]
                                │
                                ▼ scripts/render_md.py + assets/skins/*.ttl
                A4 PDF / 16:9 슬라이드 PDF (+ 1920×1080 PNG) + 5종 벡터 다이어그램
```

## 주요 기능 (`v0.2.0`)

- **Markdown 기준 직접 렌더링 (`scripts/render_md.py`)**:
  - 일반 Markdown, Obsidian 콜아웃(`> [!decision|hypothesis|important]`)·위키링크·`- [ ]` 체크리스트, 자동 비율 표, `---` 페이지/슬라이드 구분을 별도 YAML 작성 없이 바로 렌더링
  - **DDS 시맨틱 주석 호환**: `document-design-system`이 출력한 `<!-- dds {"semantic": [...]} -->` 주석을 숨김 처리하면서 `Decision`→결정문 배지, `Assumption`/`Claim`→가설 박스, `Policy`/`Constraint`/`Risk`/`Rationale`→콜아웃으로 자동 승격
- **Turtle(`.ttl`) 디자인 스킨 정본 (`assets/skins/*.ttl`)**:
  - `editorial.ttl`(기본: `#17365D` 네이비, `#BF4520` 번트 탠저린, `#2D3142` 잉크, `#F5F5F5` 페이퍼)과 `corporate.ttl` 제공
  - `scripts/ttl_skin.py`가 `rdflib`로 로드하며 WCAG 대비비와 타이포 위계(`title > section > subsection > body > small`)를 자동 검증
- **에디토리얼 벡터 다이어그램 5종 (` ```diagram <variant> `)** 및 **지표 카드(` ```metrics `)**:
  - `steps` (단계 전개 + 조건 목록 `items:` + 하단 `foundation:`), `boundary` (경계 영역 + `~muted`/`~divided`), `pipeline` (3~6단계 입출력 슬롯), `layers` (수직 계층 스택), `cycle` (3~4노드 순환 루프)
  - 다이어그램당 강조 노드(`*`) 최대 2개 한도를 자동 검증
- **이중 매체 출력**: A4 세로형(`--layout document`) 및 16:9 슬라이드(`--layout slides`, `--export-png-dir --png-dpi 144`로 정확한 `1920×1080` PNG 동시 생성)

## 설치

```bash
npx skills add WMJOON/report-design
```

또는 스킬 폴더를 직접 복사합니다.

```bash
cp -R skills/reportlab-design-system ~/.claude/skills/
```

한국어 렌더링을 위해 `NotoSansKR-Regular.ttf`, `NotoSansKR-SemiBold.ttf`, `NotoSansKR-Bold.ttf`를 `~/Library/Fonts/`에 두거나 실행 시 `--font-dir`로 경로를 지정합니다.

## 사용 예시

A4 문서 PDF:

```bash
uv run --with reportlab --with pypdf --with rdflib python3 skills/reportlab-design-system/scripts/render_md.py \
  --input skills/reportlab-design-system/examples/sample-handbook.md \
  --skin skills/reportlab-design-system/assets/skins/editorial.ttl \
  --layout document \
  --output ./output-handbook.pdf
```

16:9 슬라이드 PDF + `1920×1080` PNG 슬라이드:

```bash
uv run --with reportlab --with pypdf --with rdflib python3 skills/reportlab-design-system/scripts/render_md.py \
  --input skills/reportlab-design-system/examples/sample-slides.md \
  --skin skills/reportlab-design-system/assets/skins/editorial.ttl \
  --layout slides \
  --output ./output-slides.pdf \
  --export-png-dir ./slides-png \
  --png-dpi 144
```

자세한 문법과 스킨 커스터마이징은 [SKILL.md](skills/reportlab-design-system/SKILL.md), [markdown-guide.md](skills/reportlab-design-system/references/markdown-guide.md), [diagram-grammar.md](skills/reportlab-design-system/references/diagram-grammar.md)를 참고하세요.

## 라이선스

MIT
