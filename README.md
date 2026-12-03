# report-design

토큰 기반 ReportLab 디자인 시스템과 [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) 스타일의 네이티브 벡터 다이어그램을 결합해 **한국어 A4 문서·강의교재·브리프**와 **16:9 발표 슬라이드 PDF(`1920×1080` PNG 출력 지원)**를 생성하는 Agent Skill입니다.

## 주요 기능

- **이중 매체 레이아웃**: 세로형 A4(`layouts/document.yaml`) 및 16:9 와이드스크린 슬라이드(`layouts/presentation.yaml`, `1.35×` 슬라이드 스케일 + `--export-png-dir --png-dpi 144`로 정확한 `1920×1080` PNG 슬라이드 동시 출력)
- **에디토리얼 벡터 다이어그램 5종 (`type: diagram`)**:
  - `steps`: 가로 단계 전개 + 선택적 조건 목록 카드(`items`) + 선택적 하단 공통 기반 바(`foundation`)
  - `boundary`: 좌→우 경계 영역 컨테이너 + 중첩 카드(`cards`) / 구분선(`divided`) 블록
  - `pipeline`: 3~6단계 입출력 슬롯 파이프라인과 정렬된 내부 구분선
  - `layers`: 수직 아키텍처 계층 스택(peer 박스 및 `down`/`up` 방향 화살표)
  - `cycle`: 3노드·4노드 직교 순환 루프(선택적 중앙 라벨)
- **디자인 토큰 및 자동 검증**:
  - 기본 기업형(`assets/design-tokens.yaml`)과 에디토리얼 프리셋(`assets/design-tokens-editorial.yaml`: `#17365D` 네이비, `#BF4520` 번트 탠저린, `#2D3142` 잉크, `#F5F5F5` 페이퍼)
  - WCAG 대비비 검증, 다열 동일 컴포넌트 제약, 다이어그램당 강조 노드(`accent: true`) 최대 2개 한도 검증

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
uv run --with reportlab --with pypdf python3 skills/reportlab-design-system/scripts/render_design_system.py \
  --tokens skills/reportlab-design-system/assets/design-tokens-editorial.yaml \
  --layout skills/reportlab-design-system/layouts/document.yaml \
  --content skills/reportlab-design-system/examples/editorial-diagram-document.yaml \
  --output ./output-document.pdf
```

16:9 슬라이드 PDF + `1920×1080` PNG 슬라이드:

```bash
uv run --with reportlab --with pypdf python3 skills/reportlab-design-system/scripts/render_design_system.py \
  --tokens skills/reportlab-design-system/assets/design-tokens-editorial.yaml \
  --layout skills/reportlab-design-system/layouts/presentation.yaml \
  --content skills/reportlab-design-system/examples/editorial-diagram-presentation.yaml \
  --output ./output-slides.pdf \
  --export-png-dir ./slides-png \
  --png-dpi 144
```

자세한 스키마와 계약은 [skills/reportlab-design-system/SKILL.md](skills/reportlab-design-system/SKILL.md) 및 [diagram-grammar.md](skills/reportlab-design-system/references/diagram-grammar.md)를 참고하세요.

## 라이선스

MIT
