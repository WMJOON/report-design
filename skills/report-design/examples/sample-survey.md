---
eyebrow: REPORT-DESIGN | SURVEY CHARTS | DEMO ONLY
title: 조사 보고서 차트 샘플 (flow · dotgrid · share · upset)
subtitle: 가상의 게시판과 가상의 수치만 사용한 예시입니다.
footer_left: REPORT-DESIGN SURVEY DEMO · 가상 데이터
footer_right: 2099.12.31
---

---

## FLOW :: 6,000건을 모아 2,000건을 집계했다

```diagram flow
eyebrow: METHOD · 수집에서 집계까지
unit: 건
- source | 게시판 가 | 3,400 | 1,500
- source | 게시판 나 | 1,900 | 900
- source | 게시판 다 | 500 | 420
- source | 게시판 라 | 200 | 180
- stage | 조사 대상 분야 | 3,000
- drop | 다른 분야 | 3,000
- stage | 중복을 뺀 뒤 | 2,400
- drop | 겹친 글 | 600
- stage | 집계한 글 | 2,000 *
- drop | 기준 미달 | 390
- drop | 본문을 못 읽음 | 10
basis: 게시판 4곳의 글 6,000건
asof: 2099년 12월 1일
source: 각 게시판의 공개 목록
check: direct
note: 제목에 분야가 드러나지 않는 글은 빠졌을 수 있음
```

---

## DOTGRID :: 신규만 받는 글은 여섯 건 중 한 건

```diagram dotgrid
eyebrow: COMPOSITION · 집계한 글 2,000건
shape: ring
unit: 건
- 신규만 | 340 *
- 신규와 경험자 모두 | 1,660
basis: 집계한 글 2,000건
source: 각 게시판의 공개 목록
check: direct
```

---

## DOTGRID (GRID) :: 조건을 숨긴 글 120건

```diagram dotgrid
eyebrow: HIDDEN CONDITION · 조건 없음으로 표시된 글
unit: 건
- 본문에서 조건을 요구 | 120 *
- 실제로 조건 없음 | 1,000
```

---

## SHARE :: 신규가 지원할 수 있는 글은 36%

```diagram share
eyebrow: SHARE · 게시판 가의 글
unit: 건
- 신규만 | 400 *
- 모두 가능 | 1,400
- 조건 없음 | 1,800
- 그 밖의 글 | 6,400
basis: 게시판 가의 글 10,000건
asof: 2099년 12월 1일
source: [가상 연구소 보고서](https://example.org/report)
check: reported
note: 본문은 읽지 않고 검색 조건별로 센 건수. 위 그림과 기준이 달라 비교할 수 없음
```

---

## UPSET :: 한 곳만 보면 놓치는 글이 많다

```diagram upset
eyebrow: OVERLAP · 게시판 사이에 겹친 글
unit: 건
sets: 게시판 가 | 게시판 나 | 게시판 다 | 게시판 라
totals: 1,180 | 790 | 290 | 150
other: 그 밖 | 50
- 게시판 가 | 930
- 게시판 나 | 550
- 게시판 다 + 게시판 라 | 140 *
- 게시판 가 + 게시판 나 | 210
- 게시판 다 | 120
basis: 집계한 글 2,000건
source: 각 게시판의 공개 목록
check: direct
```

---

## BAR :: 기존 차트에도 근거를 붙인다

```diagram bar
eyebrow: REASONS · 복수 응답
unit: %
- 바로 일할 수 있어서 | 61.7 *
- 기존 방식이 어려워서 | 40.0
- 더 효율적이어서 | 23.3
basis: 담당자 60명, 복수 응답
asof: 2099년 2월
source: [가상 설문](https://example.org/survey)
check: 미확인
```
