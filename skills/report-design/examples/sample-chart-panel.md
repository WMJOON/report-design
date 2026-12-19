---
title: 차트 패널 검수
subtitle: 공통 패널과 svgchart
---

## 개요

네이티브 차트와 svgchart 가 같은 패널을 쓰는지 확인하는 검수 문서다.

## 01. 개념도

```diagram svgchart label=88%
eyebrow: TRUST CALIBRATION
path: figures/trust-calibration.svg
theme: inherit
data_kind: conceptual
caption: 실제 역량과 주관적 신뢰의 관계를 설명하기 위한 개념도.
```

```diagram svgchart label=88%
eyebrow: ADAPTIVE TRUST CALIBRATION
path: figures/adaptive-trust.svg
data_kind: conceptual
caption: 역량이 바뀐 뒤 신뢰가 늦게 따라오는 구간과 보정 단서.
```

```diagram svgchart label=88%
eyebrow: RELIABILITY DIAGRAM
path: figures/reliability-diagram.svg
data_kind: synthetic
caption: 구간별 정확도 곡선의 읽는 법. 값은 예시다.
```

```diagram quadrant label=92%
eyebrow: APPROPRIATE RELIANCE · 판단과 행동
x: AI 오답 | AI 정답
y: 인간 거부 | 인간 수용
quadrants: 과잉 의존 | 적절한 수용 | 적절한 거부 | 과소 의존
- 오답 수용 | tl
- 정답 수용 | tr *
- 오답 거부 | bl *
- 정답 거부 | br
caption: 정오가 판정 가능한 단순 과업의 개념적 행동 분류.
```

## 02. 실측 ECE

```diagram bar label=88%
eyebrow: CIFAR-100 · ResNet-110 (SD)
unit: %
decimals: 2
- 보정 전 | 12.67
- 히스토그램 비닝 | 2.46
- 등위 회귀 | 4.16
- 온도 스케일링 | 0.96 *
caption: Guo et al. (2017), Table 1 및 Figure 4. 실측 ECE.
```

```diagram cycle
eyebrow: 보정 순환
- 측정 | 오차 집계
- 조정 | 임계값
- 위임 | 범위 확대
- 점검 | 사후 검수
```

본문 문장이 이어진다. 패널과 캡션이 쪽 경계에서 갈라지지 않는지 본다. 본문 문장이 이어진다. 패널과 캡션이 쪽 경계에서 갈라지지 않는지 본다.
