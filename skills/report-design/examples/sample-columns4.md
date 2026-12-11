---
eyebrow: REPORT-DESIGN | COLUMNS 4 | DEMO ONLY
title: 4칼럼 그림 목록 발표 샘플
subtitle: 가상의 사업 지표와 일정만 사용한 16:9 예시입니다. 한 줄에 그림 넷, 또는 글 카드와 그림을 섞어 놓습니다.
footer_left: REPORT-DESIGN COLUMNS 4 · 가상 데이터
footer_right: 2099.12.31
---

---

## 그림 목록 · 한 줄에 그림 넷

`````columns 4
````diagram bar
eyebrow: 매출 · 가상
unit: 억
- 클라우드 | 124 *
- 구독 | 86
- 교육 | 14
````
|||
````diagram line
eyebrow: 이익률 · 가상
series: 클라우드 | 교육
unit: %
- Q1 | 8 | -1
- Q2 | 10 | 0
- Q3 | 12 | 1 *
- Q4 | 11 | 2
````
|||
````diagram timeline
eyebrow: 일정 · 가상
- Q1 | 정의 | 범위 확정
- Q2 | 시제품 | 내부 시험
- Q3 | 베타 | 고객 30곳 *
````
|||
````diagram gantt
eyebrow: 계획 · 가상
columns: 1주 | 2주 | 3주 | 4주
- 설계 | 1-2
- 개발 | 2-4 *
- 점검 | 4
````
`````

---

## 글 카드 셋과 그림 하나

`````columns 4
### 범위

- 가상 고객 30곳
- 핵심 흐름 2개
|||
### 일정

- 3분기 공개 베타
- 4분기 정식 출시
|||
### 위험

- 결제 연동 지연
- 지원 인력 부족
|||
````diagram bar
eyebrow: 준비도 · 가상
unit: %
- 기능 | 80 *
- 문서 | 55
- 지원 | 40
````
`````
