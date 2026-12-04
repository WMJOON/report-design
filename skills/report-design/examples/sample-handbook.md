---
eyebrow: EDITORIAL HANDBOOK | MARKDOWN + TTL DEMO | FICTIONAL DATA
title: 마크다운에서 바로 만드는 벡터 다이어그램 보고서
subtitle: DDS가 렌더링한 .md 파일이나 일반 Obsidian 노트를 TTL 스킨으로 A4 PDF와 16:9 슬라이드로 변환하는 가상 예시입니다.
footer_left: REPORT-DESIGN MD+TTL DEMO · 가상 데이터
footer_right: 2099.12.31
---

> [!important] 핵심 설계 원칙: 입력은 Markdown, 스타일 정본은 Turtle(.ttl)
> 문서를 작성할 때 복잡한 YAML을 조립하지 않습니다. 일반 `.md` 파일(또는 DDS가 렌더링한 `.md`)을 그대로 입력하고, 흐름·경계·파이프라인이 드러나는 구간만 간결한 `diagram` 블록으로 표현합니다.

```diagram steps
eyebrow: STAGE PROGRESSION · 가상 운영 체계의 4단계 전개
- PHASE 01 | 규약 정의 | 입출력 스키마 분리 | 고정 규칙 + 외부 맥락
- PHASE 02 | 구간 연결 | 선행 → 후행 핸드오프 | 부서 간 이음새 정리
- PHASE 03 | 품질 통제 | 검증 게이트 · 판정 | 자동 점검 + 사람 승인 *
- PHASE 04 | 공용 자산화 | 최소 표준 · 자율 조합 | 공유 → 승격 → 재사용
```

## 5종 다이어그램 문법 한눈에 보기

| 변형 | 핵심 용도 | 권장 노드 수 | 강조 규칙 |
|---|---|---|---|
| `steps` | 단계 전개·조건 목록·공통 기반 결합 | 2~5단계 (A4) | `*` 표시 최대 2개 |
| `boundary` | 고정 코어와 외부 주입 경계 분리 | 2~4영역 (A4) | 핵심 영역 1개 |
| `pipeline` | 단계별 입출력 슬롯과 검증 지점 표시 | 3~6단계 (A4) | 승인 게이트 1개 |
| `layers` | 수직 아키텍처 계층 및 방향 표시 | 2~5계층 (A4) | 핵심 계층 1개 |
| `cycle` | 순환 개선 루프와 중앙 목표 표시 | 3~4노드 | 핵심 단계 1개 |

<!-- dds {"id": "dec-goal", "semantic": ["Decision"], "presentation": "decision"} -->
DDS에서 렌더링된 `<!-- dds {...} -->` 시맨틱 주석이 포함된 마크다운도 별도 전처리 없이 결정문·가설·정책 박스로 자동 변환됩니다.

<!-- pagebreak -->

## SECTION 01 | BOUNDARY & HANDOFF :: 경계 분리와 단계별 자산 조건

```diagram boundary
eyebrow: BOUNDARY · 재활용성을 지키는 고정 규약 vs 외부 주입 분리
[코어 규약 (고정) *]
- 필수 스키마 | 산출물 섹션 구조 · 고유 검증 규칙
- 선택 스타일 | 세부 품질 기준 (필요 시 확장)
[외부 맥락 주입 (가변) ~muted]
- 공유 경로 설정 | 출력 경로 · 파일 네이밍 규칙
- 실행 시점 맥락 | 대상 범위 · 실행 시점 · 담당자
[출력 및 검수 ~divided]
- 일관된 품질 초안 | 자동 산출물은 검토용 초안으로 취급
- 최종 사람 검수 | 자동화 품질 ↔ 유지보수 균형 유지
```

```diagram steps
eyebrow: HANDOFF · 선행 설계에서 자산 조건까지의 흐름
- 01 · UPSTREAM | 목적 · 맥락 · 형식 | 누가·언제·어떤 상황에서\n사용하는지 먼저 정의 *
- 02 · DOWNSTREAM | 출력 → 다음 입력 | 연결 없는 국소 자동화는\n전체 병목을 해소하지 못함
- 03 · ASSET 조건 | 재사용 산출물 | items: 1. 나중에 검색해 찾을 수 있다 ; 2. 다른 산출물과 연결된다 ; 3. 시간이 지나도 유효하다 ; 4. 생성 이력을 추적할 수 있다
foundation: 최소 공통 레이어 (맞춰야 할 2가지) | 1) 표준 저장 경로·스키마  +  2) 반복 공용 모듈 5유형(요약·정리·초안·검토·저장)
```

### 경계 설계 자가 점검 체크리스트

#### 검증 전 필수 확인 항목

- [ ] 일회성 샘플 맥락이 고정 규약 내부에 섞여 있지 않은가?
- [ ] 다이어그램당 강조 색상(`*`)이 1~2개 핵심 지점에만 쓰였는가?
- [ ] 앞 단계의 출력 형식이 다음 단계 입력 규약과 일치하는가?
- [ ] 테마 TTL의 WCAG 대비비 검증을 통과했는가?

<!-- pagebreak -->

## SECTION 02 | PIPELINE, LAYERS & CYCLE :: 파이프라인과 계층·순환 구조

```metrics
- 지표 1 · 누적 정확도 | 95%^6 ≈ 74% | 단계마다 95% 성공해도 6단계 누적 시 급락
- 지표 2 · 검증 게이트 | 1회 / 흐름 | 핵심 판단 구간에 사람 검토 지점 배치
- 지표 3 · 강조 한도 | ≤ 2 노드 | 강조 색상 남용을 검증 단계에서 차단
```

```diagram pipeline
eyebrow: 6-STAGE PIPELINE · 단계별 독립 검증과 승인 구간 강조
- 01 Collect | collect | raw/
- 02 Clean | normalize | clean.csv
- 03 Score | evaluate | summary
- 04 Gate | review [HITL] | 판단·승인 *
- 05 Draft | compose | draft.md
- 06 Archive | publish | archive/
```

```diagram layers
eyebrow: LAYER STACK · 3계층 가상 플랫폼 구조
direction: down
- 01 · INTERFACE | 사용자 접점 | items: CLI 명령 ; 에디터 패널 ; PDF 출력
- 02 · CONTROL | 규약 검증 및 조율 | 스키마·대비비·밀도 한도를 사전 검증 *
- 03 · STORAGE | 표준 저장소 ~muted | items: TTL 스킨 ; Markdown 원문 ; 아카이브
```

```diagram cycle
eyebrow: IMPROVEMENT LOOP · 개인 실험이 팀 자산으로 쌓이는 순환
center: 지속 자산화
- 01 | 자율 실행 | 각자 업무 맥락에 맞춰 조합 실행
- 02 | 방법 공유 | 결과물이 아닌 해결 절차를 기록 *
- 03 | 공용 승격 | 반복 패턴을 팀 공용 규약으로 승격
- 04 | 기여 인정 | 공유 이력을 팀 역량 지표로 축적
```
