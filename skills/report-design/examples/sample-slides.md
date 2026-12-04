---
eyebrow: EDITORIAL SLIDES | 16:9 MARKDOWN + {LAYOUT, THEME}.TTL | DEMO ONLY
title: 마크다운 기반 16:9 발표 슬라이드
subtitle: 전용 표지(1장)와 동일한 리딩 라인에 고정된 본문 헤드라인(2~5장), 그리고 5종 벡터 다이어그램을 1920×1080 PNG까지 한 번에 출력합니다.
footer_left: REPORT-DESIGN SLIDES DEMO · 가상 데이터
footer_right: 2099.12.31
---

---

## SLIDE 01 | ORG LOOP :: 최소 공통 레이어 위에서 개인 역량이 축적되는 순환

```diagram steps
eyebrow: ORG LOOP · 최소 공통 레이어 위에서 쌓이는 가상 순환 흐름
- 00 | 자율 조합 | 각 팀 방식대로 조합 실행
- 01 · 공유 | 방법 기록 | 어떻게 해결했는지 공유 *
- 02 · 개선 | 공용 승격 | 반복 패턴을 표준화
- 03 · 인정 | 역량 축적 | 공유 기여를 자산으로 연결
foundation: 최소 공통 레이어 (맞춰야 할 2가지) | 1) 표준 저장 경로·스키마  +  2) 반복 공용 모듈 5유형(요약·정리·초안·검토·저장)
```

---

## SLIDE 02 | BOUNDARY ARCHITECTURE :: 고정 코어 규약과 외부 맥락의 경계 분리

```diagram boundary
eyebrow: BOUNDARY · 재활용성을 지키는 고정 규약 vs 외부 주입
[코어 규약 (고정) *]
- 필수 스키마 | 산출물 구조 · 고유 로직
- 선택 규칙 | 세부 품질 기준
[외부 주입 (가변) ~muted]
- 경로 규약 | 출력 위치 · 파일 네이밍
- 실행 맥락 | 목적 · 시점 · 담당자
[출력 및 검수 ~divided]
- 일관된 초안 | 자동 생성 결과물
- 최종 검수 | 자동화 ↔ 유지보수 균형
```

> [!important] 핵심 원칙
> 일회성 맥락을 고정 규약 안에 넣지 않고 외부에서 주입해야 여러 팀과 프로젝트에서 재활용할 수 있습니다.

---

## SLIDE 03 | VERIFICATION PIPELINE :: 5단계 독립 검증 파이프라인과 승인 게이트

```diagram pipeline
eyebrow: 5-STAGE PIPELINE · 승인 게이트 중심 흐름
- 01 Collect | collect | raw/
- 02 Score | score | metrics.csv
- 03 Gate | review [HITL] | 판단·승인 *
- 04 Draft | draft | draft.md
- 05 Save | publish | release/
```

> [!decision] 설계 원칙
> 각 단계의 출력 스키마와 종료 조건을 분리하고, 최종 판단 구간에 사람 검토 게이트를 고정합니다.

---

## SLIDE 04 | IMPROVEMENT CYCLE :: 개인 실험이 조직 자산으로 축적되는 4단계 순환

```diagram cycle
eyebrow: IMPROVEMENT LOOP · 순환 개선 구조
center: 지속 자산화
- 01 | 자율 실행 | 각자 업무 맥락에 맞춰 조합 실행
- 02 | 방법 공유 | 결과물이 아닌 해결 절차를 기록 *
- 03 | 공용 승격 | 반복 패턴을 팀 공용 규약으로 승격
- 04 | 기여 인정 | 공유 이력을 팀 역량 지표로 축적
```
