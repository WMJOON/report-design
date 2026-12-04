# DDS (`document-design-system`) & Obsidian Integration Guide

`report-design`은 **Markdown(`.md`)** 을 기준으로 동작하므로, `document-design-system`(DDS)이 생성한 구조화 마크다운이나 Obsidian 볼트의 노트를 별도 YAML 변환 없이 바로 PDF·슬라이드로 렌더링할 수 있습니다.

## 1. End-to-End 파이프라인 (DDS → `report-design`)

```text
DDS Turtle (.ttl)
   │  (validate.py + evaluate.py)
   ▼
DDS render.py → annotated.md  (<!-- dds {"semantic": [...]} --> 포함)
   │
   ├─▶ (선택) 핵심 흐름 구간에 ```diagram <variant> 블록 추가
   ▼
report-design render_md.py --layout document|slide --theme editorial|corporate
   │
   ▼
A4 PDF  또는  16:9 슬라이드 PDF + 1920×1080 PNG
```

## 2. DDS 시맨틱 주석 자동 승격 규칙

`render_md.py`는 `<!-- dds {...} -->` 주석을 PDF에 노출하지 않고, 바로 뒤따르는 문단의 시맨틱 역할을 읽어 전용 시각 컴포넌트로 자동 변환합니다.

| DDS `semantic` / `presentation` 값 | `report-design` 렌더링 결과 | 시각 특징 |
|---|---|---|
| `Decision` (또는 `presentation: "decision"`) | `decision` 배지 박스 | 왼쪽 `primaryColor` 네이비 배지 + 우측 본문 |
| `Assumption`, `Claim`, `Hypothesis`, `DecisionQuestion` | `hypothesis` 박스 | `surfaceAccentColor` 배경 + `accentColor` 테두리 |
| `Policy`, `Constraint`, `Risk`, `Rationale`, `Critique`, `UnresolvedIssue`, `Requirement` | `callout` 블록 | 왼쪽 2pt `accentColor` 세로 강조선 + 라벨 |
| 그 외 (`Description`, `Evidence` 등) | 일반 `body` 문단 | `layout/*.ttl` 본문 타이포 적용 |

### 예시 (DDS 출력물 그대로 입력)
```markdown
<!-- dds {"id": "crit-1", "semantic": ["Criterion"]} -->
평가 기준: 모든 배포 산출물은 사전 스키마 검증을 통과해야 합니다.

<!-- dds {"id": "dec-1", "semantic": ["Decision"], "presentation": "decision"} -->
1차 파일럿은 A4 문서와 16:9 슬라이드 동시 출력을 기본 워크플로우로 채택합니다.
```

## 3. Obsidian 노트 호환 규칙

| Obsidian 문법 | `report-design` 처리 방식 |
|---|---|
| `[[폴더/문서명\|표시 이름]]` / `[[문서명]]` | 링크 꺾쇠를 제거하고 `표시 이름` 또는 `문서명` 텍스트로 깔끔하게 출력 |
| `> [!decision] 제목` | `decision` 배지 박스로 변환 |
| `> [!hypothesis] 제목` | `hypothesis` 강조 박스로 변환 |
| `> [!important]`, `> [!note]`, `> [!tip]`, `> [!warning]` | 왼쪽 강조선이 있는 `callout`으로 변환 |
| `- [ ] 항목` / `- [x] 항목` | 2열 체크리스트 그리드(`□` / `✓`)로 변환 |
| YAML Frontmatter (`title`, `eyebrow`, `subtitle`, `footer_left`, `footer_right`) | 표지 헤더 및 페이지 바닥글 메타데이터로 활용 (기타 커스텀 키는 무시) |
