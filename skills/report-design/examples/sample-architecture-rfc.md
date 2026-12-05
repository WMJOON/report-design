---
eyebrow: ARCHITECTURE RFC | RFC-2099-04 | FICTIONAL EXAMPLE
title: 이벤트 기반 문서 검증 파이프라인 아키텍처 제안
subtitle: 정본 추적성과 렌더링 속도를 동시에 확보하기 위한 3계층 분리 설계안입니다.
footer_left: ARCHITECTURE RFC · 가상 데이터
footer_right: v1.0 · 2099.12.31
---

<!-- dds {"id": "ctx-1", "semantic": ["Problem"]} -->
현재 문서 변환 작업은 파싱·검증·렌더링 로직이 단일 스크립트에 혼재되어 있어, 새로운 출력 포맷을 추가할 때마다 기존 레이아웃 규칙이 흔들리는 문제가 있습니다.

<!-- dds {"id": "dec-main", "semantic": ["Decision"], "presentation": "decision"} -->
레이아웃·타이포 정본과 브랜드 컬러 테마를 Turtle(`.ttl`)로 직교 분리하고, 검증 단계를 렌더링 이전에 독립 게이트로 배치합니다.

## 1. 시스템 경계 및 계층 구조

```diagram boundary
eyebrow: SYSTEM BOUNDARY · 코어 검증 엔진과 외부 입출력 분리
[입력 어댑터]
- Markdown 파서 | 일반 MD · Obsidian · DDS 주석 인식
- TTL 로더 | layout/*.ttl 및 theme/*.ttl 로드
[코어 검증 엔진 *]
- 구조 계약 검사 | Heading 계층 · Slide 헤드라인 필수 체크
- 시각 안전성 검사 | WCAG 대비비 · 강조 노드(≤2) 검증
[출력 백엔드 ~divided]
- A4 PDF 엔진 | 계층형 문서 조판
- 16:9 슬라이드 엔진 | 1920×1080 PNG 동시 생성
```

### 1.1 3계층 플랫폼 아키텍처

```diagram layers
eyebrow: ARCHITECTURE STACK · 3계층 책임 분리
direction: down
- 01 · INTERFACE | 사용자 및 에이전트 접점 | items: CLI ; 스킬 훅 ; 배치 스크립트
- 02 · CONTROL | 검증 및 조율 계층 | 스키마·대비비·구조 계약 사전 검증 *
- 03 · ASSETS | 표준 정본 저장소 ~muted | items: layout/*.ttl ; theme/*.ttl ; examples/*.md
```

## 2. 처리 파이프라인 및 전환 계획

```diagram pipeline
eyebrow: EXECUTION PIPELINE · 5단계 무결성 보장 흐름
- 01 Parse | parse_md | AST
- 02 Load | ttl_loader | Tokens
- 03 Check | validate * | Contract OK
- 04 Build | reportlab | PDF
- 05 Export | pdftoppm | PNG
```

<!-- dds {"id": "risk-1", "semantic": ["Risk"]} -->
기존 YAML 픽스처에 의존하는 레거시 워크플로우는 Markdown 변환 전까지 단계적 마이그레이션 기간이 필요합니다.

| 항목 | 기존 방식 | 제안 아키텍처 | 비고 |
|---|---|---|---|
| 디자인 정본 | YAML 토큰 + 레이아웃 | `{layout, theme}.ttl` | 테마 내 타이포 혼입 차단 |
| 콘텐츠 입력 | 전용 YAML 스키마 | 순수 Markdown(`.md`) | DDS·Obsidian 즉시 호환 |
| 다이어그램 | 외부 SVG 별도 제작 | 내장 ReportLab 벡터 13종 + 차트 | 폰트·컬러 일체화 |

## 3. 전환 원칙과 위험 대응

```columns 3
#### 01 · 정본 일원화
레이아웃·테마 정본을 `.ttl` 한 곳에 두고, 렌더러는 이를 읽기만 합니다.

- YAML 이중 관리 금지
- 변경 이력은 Git 기준
|||
#### 02 · 사전 검증
렌더링 전에 구조 계약과 WCAG 대비비를 검사해 실패를 조기에 드러냅니다.

- 헤딩 단계 누락 차단
- 강조 노드 최대 2개
|||
#### 03 · 점진 전환
레거시 입력은 변환 기간 동안 병행 지원하고, 검증된 모듈부터 순서대로 옮깁니다.

- 모듈별 전환 체크
- 회귀 페이지 수 고정
```

### 3.1 위험 요인별 대응

```grid 2x2
#### 렌더러 회귀
레이아웃 변경이 기존 문서의 페이지 수를 바꿀 수 있습니다. 예시 문서마다 `--expect-pages`로 고정합니다.
|||
#### 폰트 누락
실행 환경에 한글 폰트가 없으면 렌더링이 멈춥니다. `--font-dir` 경로를 명시하고 사전 점검합니다.
|||
#### 테마 대비 부족
사용자 테마가 대비비 기준을 밑돌 수 있습니다. 로더가 WCAG 기준 미달 테마를 거부합니다.
|||
#### 다이어그램 과밀
노드가 많으면 카드 글자가 작아집니다. 다이어그램당 권장 노드 수를 넘기면 표나 목록으로 나눕니다.
```
