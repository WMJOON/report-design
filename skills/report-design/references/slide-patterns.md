# 16:9 Slide Deck Composition Patterns (`--layout slide`)

`assets/layout/slide.ttl`은 16:9 와이드스크린(`13.333" × 7.5"`)과 **슬라이드별 Headline(`20.5pt Bold`)** 체계를 고정합니다. 아래 6가지 슬라이드 아키타입을 조합해 일관된 발표 덱을 빠르게 구성할 수 있습니다.

## 슬라이드 설계 원칙
- 프론트매터(`title`, `subtitle`, `eyebrow`) 바로 뒤에 `---`를 두면 **전용 표지 슬라이드(Cover, `32pt`)** 가 생성됩니다.
- 모든 본문 슬라이드는 `SlideHeaderFlowable`을 통해 `eyebrow` 유무와 무관하게 **헤드라인(`20.5pt Bold`)의 크기와 Y 좌표(Reading Line)가 항상 동일**하게 고정됩니다.
- `---`로 슬라이드를 구분하고, **모든 본문 슬라이드에 `#` 또는 `##` 헤드라인을 정확히 1개** 둡니다(`## EYEBROW :: 핵심 결론형 헤드라인` 권장).
- 헤드라인 바로 아래 첫 문단은 **리드(lead, `12pt`, muted 색)** 로 렌더링됩니다. 슬라이드의 결론을 한두 문장으로 먼저 말할 때 씁니다. 헤드라인과 리드 사이에 다른 블록이 끼면 일반 본문으로 처리됩니다.
- 슬라이드 1장에는 **시각 요소 1개**(다이어그램 1개 또는 표 1개 또는 지표 3열) + **짧은 결론 1개**(`> [!decision]` 또는 `> [!important]`)만 배치합니다.

---

## 아키타입 1: 전용 표지 + 다음 슬라이드 로드맵 (`Cover Slide + Steps`)
```markdown
---
eyebrow: STRATEGY BRIEF | Q3 ROADMAP
title: 분기별 운영 체계 고도화 계획
subtitle: 핵심 병목 해소와 팀 공용 자산화를 위한 4단계 실행안입니다.
footer_left: PRODUCT OPS · INTERNAL
footer_right: 2099.07.01
---

---

## ROADMAP :: 4단계 실행 로드맵

```diagram steps
eyebrow: 4-PHASE EXECUTION PLAN
- PHASE 01 | 현황 진단 | 병목 구간 측정
- PHASE 02 | 규약 분리 | 입출력 스키마 고정 *
- PHASE 03 | 검증 자동화 | 게이트 기준 적용
- PHASE 04 | 공용 확산 | 팀 템플릿 등록
```
```

## 아키타입 2: 핵심 지표 3열 + 가설 (`Metrics + Hypothesis`)
```markdown
---

## KEY METRICS :: 현행 파이프라인의 3대 병목 지표

```metrics
- 수동 검수 시간 | 4.5시간 | 건당 평균 검토 소요 시간
- 재작업 비율 | 28% | 형식 불일치로 인한 반려율
- 목표 단축률 | -65% | 표준 템플릿 도입 시 예상 절감
```

> [!hypothesis] 개선 가설
> 입력 포맷을 Markdown으로 일원화하고 검증 게이트를 자동화하면, 재작업 비율을 10% 이하로 낮출 수 있습니다.
```

## 아키타입 3: 경계 아키텍처 + 핵심 원칙 (`Boundary + Callout`)
```markdown
---

## ARCHITECTURE :: 고정 코어와 가변 맥락의 분리 구조

```diagram boundary
eyebrow: SEPARATION OF CONCERNS
[고정 레이어 *]
- 레이아웃 규약 | A4 · 16:9 타이포 고정
- 검증 엔진 | 대비비·구조 계약 검사
[가변 레이어 ~muted]
- 브랜드 테마 | 컬러·폰트 패밀리 교체
- 원문 콘텐츠 | Markdown 문서
[산출물 ~divided]
- PDF 문서 | 인쇄·배포용 정본
- PNG 슬라이드 | 1920×1080 발표 이미지
```

> [!important] 핵심 원칙
> 타이포그래피는 레이아웃에 고정하고 컬러만 테마로 분리해야 브랜드 교체 시에도 레이아웃이 깨지지 않습니다.
```

## 아키타입 4: 파이프라인 + 의사결정 배지 (`Pipeline + Decision`)
```markdown
---

## WORKFLOW :: 5단계 검증 파이프라인과 승인 게이트

```diagram pipeline
eyebrow: 5-STAGE VERIFICATION FLOW
- 01 Collect | collect | raw.md
- 02 Lint | validate | lint.ok
- 03 Gate | review [HITL] | 승인·반려 *
- 04 Build | render | slides.pdf
- 05 Export | png-144 | 1920×1080
```

> [!decision] 운영 결정
> 3단계 사람 검토 게이트를 통과한 산출물만 정본 태그와 슬라이드 배포 채널로 승격합니다.
```

## 아키타입 5: 비교 표 + 서브헤드 (`Subhead + Table`)
```markdown
---

## COMPARISON :: 도입 전후 운영 방식 비교

### 4개 핵심 영역별 변화 요약

| 구분 | 기존 수작업 방식 | 신규 표준 방식 | 기대 효과 |
|---|---|---|---|
| 입력 형식 | 도구별 개별 포맷 | Markdown 단일 원문 | 작성 시간 50% 단축 |
| 스타일 관리 | 문서마다 수동 조정 | TTL 테마 파일 재사용 | 시각 일관성 100% 확보 |
| 품질 검증 | 육안 사후 점검 | 렌더링 전 자동 계약 검증 | 반려·누락 사전 차단 |
```

## 아키타입 6: 계층 스택 + 체크리스트 (`Layers + Checklist`)
```markdown
---

## READINESS :: 플랫폼 계층 구조 및 배포 전 점검

```diagram layers
eyebrow: PLATFORM LAYERS
direction: down
- 01 · UI | 사용자 접점 | items: CLI ; 에디터 ; 슬라이드 뷰어
- 02 · CONTROL | 계약 검증 엔진 | 구조·대비비·강조 한도 검증 *
- 03 · ASSETS | 표준 정본 ~muted | items: layout.ttl ; theme.ttl ; examples
```

- [x] `layout/slide.ttl` 헤드라인 계약 통과
- [x] `1920×1080` PNG 전수 시각 검수
- [ ] 발표자 노트 및 Q&A 백업 슬라이드 확인
- [ ] 최종 PDF 배포 링크 공유
```
