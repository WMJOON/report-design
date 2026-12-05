---
eyebrow: REPORT-DESIGN | NATIVE CHARTS | DEMO ONLY
title: 네이티브 차트 2종 샘플 (bar · dot)
subtitle: 가상의 사업부와 가상의 수치만 사용한 예시입니다.
footer_left: REPORT-DESIGN CHARTS DEMO · 가상 데이터
footer_right: 2099.12.31
---

---

## BAR :: 사업부별 영업이익 비교

```diagram bar
eyebrow: OPERATING PROFIT · 가상 기업 2099년
unit: 억
- 클라우드 | 1,240 *
- 구독 서비스 | 860
- 하드웨어 | 520
- 컨설팅 | 310
- 교육 | 140
caption: 강조(*) 막대만 강조색, 나머지는 테마 주색. 값은 막대 끝에 직접 적는다.
```

---

## BAR (DIVERGING) :: 사업부별 이익 증감

```diagram bar
eyebrow: CHANGE · 2098 → 2099 영업이익 증감
unit: 억
- 클라우드 | 310
- 구독 서비스 | 180
- 교육 | 25
- 컨설팅 | -60
- 하드웨어 | -240
caption: 음수가 있으면 자동으로 양방향이 된다. 증가는 주색, 감소는 강조색.
```

---

## BAR (STACKED) :: 증감을 두 요인으로 나누기

```diagram bar
eyebrow: DECOMPOSITION · 증감 = 시장 효과 + 점유 효과
series: 시장 효과 | 점유 효과
total: 순증감
unit: 억
- 클라우드 | 120 | 190
- 구독 서비스 | 90 | 90
- 교육 | 15 | 10
- 컨설팅 | 40 | -100
- 하드웨어 | 70 | -310
caption: 양수 성분은 0의 오른쪽, 음수 성분은 왼쪽으로 쌓고 점이 순증감이다.
```

---

## DOT :: 연도별 매출 비중의 이동

```diagram dot
eyebrow: SHARE · 사업부 매출 비중 2097 → 2099
series: 2097 | 2098 | 2099
unit: %
- 하드웨어 | 46.0 | 38.5 | 31.2 *
- 클라우드 | 18.0 | 24.0 | 29.5
- 구독 서비스 | 20.0 | 21.5 | 23.0
- 컨설팅 | 11.0 | 10.5 | 10.3
- 교육 | 5.0 | 5.5 | 6.0
caption: 빈 원 = 첫 연도, 작은 점 = 중간 연도, 채운 점 = 마지막 연도. 오른쪽에 첫 값 → 끝 값.
```
