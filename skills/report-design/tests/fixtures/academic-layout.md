---
title: 신뢰 보정과 신뢰 가능한 위임 (가상 예시)
subtitle: 인간-AI 상호작용과 정량적 평가 — Academic fixture
eyebrow: AGENT UX | TRUST CALIBRATION
footer_left: TRUST CALIBRATION · AGENT UX
footer_right: 2026.12.19
---

## 개요

이 문서는 연속 2단 조판의 회귀 fixture다. 제목과 개요만 전체 폭을 쓰고, 이후의 모든 콘텐츠는 왼쪽 단에서 오른쪽 단으로, 다음 쪽으로 이어진다. 섹션이 바뀌어도 쪽을 넘기지 않으며, 마지막 쪽의 두 단만 균형을 맞춘다. 수치는 모두 가상이다. This fixture mixes Korean and English technical terms such as calibration error, delegation threshold and review capacity.

## 01. 신뢰 보정의 개념

신뢰 보정(trust calibration)은 사용자가 AI의 능력에 두는 신뢰가 실제 능력과 맞는 정도를 뜻한다. 신뢰가 능력보다 높으면 과신 위임이, 낮으면 과소 활용이 생긴다. 두 오류는 비용 구조가 달라 같은 지표로 묶어 보면 안 된다.

### 계산 공식

업무별 보정 오차의 평균 절댓값을 아래처럼 정의한다.

$$
\mathrm{MACE}=\frac{1}{n}\sum_{i=1}^{n}|G_i|
$$

| 기호 | 의미 |
|---|---|
| G | 업무별 보정 오차 |
| n | 업무 유형 수 |

과신 위임의 기대 손실은 위임 건수와 오류 비용의 곱으로 놓는다.

$$
L=\sum_{k=1}^{K}p_k c_k
$$

```diagram bar label=88%
eyebrow: CALIBRATION GAP
unit: %p
- 문서 요약 | -5
- 일정 조율 | 8
- 환불 판단 | 12
- 복합 문의 | 25 *
caption: 업무별 보정 오차 (가상 데이터)
```

## 02. 평가 방법론

평가는 정의, 변수와 단위, 일반식, 가정, 계산 예시, 해석과 한계의 순서로 쓴다. Each step keeps its own units and assumptions. 평가는 정의, 변수와 단위, 일반식, 가정, 계산 예시, 해석과 한계의 순서로 쓴다. Each step keeps its own units and assumptions. 평가는 정의, 변수와 단위, 일반식, 가정, 계산 예시, 해석과 한계의 순서로 쓴다. Each step keeps its own units and assumptions. 평가는 정의, 변수와 단위, 일반식, 가정, 계산 예시, 해석과 한계의 순서로 쓴다. Each step keeps its own units and assumptions.

### 표본과 절차

표본은 업무 유형별로 층화하고 각 층에서 같은 수를 뽑는다. Reviewers are blind to the model output. 표본은 업무 유형별로 층화하고 각 층에서 같은 수를 뽑는다. Reviewers are blind to the model output. 표본은 업무 유형별로 층화하고 각 층에서 같은 수를 뽑는다. Reviewers are blind to the model output. 표본은 업무 유형별로 층화하고 각 층에서 같은 수를 뽑는다. Reviewers are blind to the model output. 표본은 업무 유형별로 층화하고 각 층에서 같은 수를 뽑는다. Reviewers are blind to the model output.

| 업무 | 건수 | 오차 | 근거 URL |
|---|---:|---:|---|
| 업무 01 | 13 | -2.1 | https://example.org/very/long/path/item-1 |
| 업무 02 | 16 | 3.2 | https://example.org/very/long/path/item-2 |
| 업무 03 | 19 | -4.3 | https://example.org/very/long/path/item-3 |
| 업무 04 | 22 | 5.4 | https://example.org/very/long/path/item-4 |
| 업무 05 | 25 | -6.5 | https://example.org/very/long/path/item-5 |
| 업무 06 | 28 | 7.6 | https://example.org/very/long/path/item-6 |
| 업무 07 | 31 | -1.7 | https://example.org/very/long/path/item-7 |
| 업무 08 | 34 | 2.8 | https://example.org/very/long/path/item-8 |
| 업무 09 | 37 | -3.9 | https://example.org/very/long/path/item-9 |
| 업무 10 | 40 | 4.0 | https://example.org/very/long/path/item-10 |
| 업무 11 | 43 | -5.1 | https://example.org/very/long/path/item-11 |
| 업무 12 | 46 | 6.2 | https://example.org/very/long/path/item-12 |
| 업무 13 | 49 | -7.3 | https://example.org/very/long/path/item-13 |
| 업무 14 | 52 | 1.4 | https://example.org/very/long/path/item-14 |
| 업무 15 | 55 | -2.5 | https://example.org/very/long/path/item-15 |
| 업무 16 | 58 | 3.6 | https://example.org/very/long/path/item-16 |
| 업무 17 | 61 | -4.7 | https://example.org/very/long/path/item-17 |
| 업무 18 | 64 | 5.8 | https://example.org/very/long/path/item-18 |
| 업무 19 | 67 | -6.9 | https://example.org/very/long/path/item-19 |
| 업무 20 | 70 | 7.0 | https://example.org/very/long/path/item-20 |
| 업무 21 | 73 | -1.1 | https://example.org/very/long/path/item-21 |
| 업무 22 | 76 | 2.2 | https://example.org/very/long/path/item-22 |
| 업무 23 | 79 | -3.3 | https://example.org/very/long/path/item-23 |
| 업무 24 | 82 | 4.4 | https://example.org/very/long/path/item-24 |
| 업무 25 | 85 | -5.5 | https://example.org/very/long/path/item-25 |

<!-- pagebreak -->

### 사분면 정리

```diagram quadrant
x: 낮음 | 높음
y: 낮음 | 높음
quadrants: 보류 | 위임 | 관찰 | 승인
- 요약 | br
- 환불 | tr
- 일정 | tl
- 복합 | bl
```

위임 임계값은 보정 오차와 오류 비용을 함께 보아 정한다. The threshold is reviewed every quarter. 위임 임계값은 보정 오차와 오류 비용을 함께 보아 정한다. The threshold is reviewed every quarter. 위임 임계값은 보정 오차와 오류 비용을 함께 보아 정한다. The threshold is reviewed every quarter. 위임 임계값은 보정 오차와 오류 비용을 함께 보아 정한다. The threshold is reviewed every quarter. 위임 임계값은 보정 오차와 오류 비용을 함께 보아 정한다. The threshold is reviewed every quarter.

## 03. 시스템 설계

```diagram cycle
측정 | 오차 집계
조정 | 임계값
위임 | 범위 확대
점검 | 사후 검수
```

설계는 측정, 조정, 위임, 점검의 순환으로 닫는다. Each loop updates the threshold with a bounded step. 설계는 측정, 조정, 위임, 점검의 순환으로 닫는다. Each loop updates the threshold with a bounded step. 설계는 측정, 조정, 위임, 점검의 순환으로 닫는다. Each loop updates the threshold with a bounded step. 설계는 측정, 조정, 위임, 점검의 순환으로 닫는다. Each loop updates the threshold with a bounded step. 설계는 측정, 조정, 위임, 점검의 순환으로 닫는다. Each loop updates the threshold with a bounded step. 설계는 측정, 조정, 위임, 점검의 순환으로 닫는다. Each loop updates the threshold with a bounded step.

### 짧은 표

| 단계 | 담당 |
|---|---|
| 측정 | 분석 |
| 조정 | 설계 |
| 점검 | 운영 |

마지막 문단들은 두 단의 길이가 비슷해지도록 균형화된다. The last page is balanced without moving earlier pages. 마지막 문단들은 두 단의 길이가 비슷해지도록 균형화된다. The last page is balanced without moving earlier pages. 마지막 문단들은 두 단의 길이가 비슷해지도록 균형화된다. The last page is balanced without moving earlier pages. 마지막 문단들은 두 단의 길이가 비슷해지도록 균형화된다. The last page is balanced without moving earlier pages.

## 참고문헌

- Smith, J. (2024). Calibrating trust in delegated agents. Journal of Fictional Studies, 12(3), 45-67. https://example.org/papers/calibrating-trust
- 김가상 (2025). 위임 임계값의 정량 평가. 가상학회지, 8(1), 1-20. https://example.org/papers/threshold
- Lee, K., & Park, S. (2023). Review capacity and error leakage. Fictional Proceedings, 101-112. https://example.org/papers/capacity
