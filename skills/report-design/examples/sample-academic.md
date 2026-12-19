---
title: 보정 확신도 기반 검수 라우팅 연구 (가상 예시)
subtitle: Calibrated-Confidence Review Routing — 한영 혼합 연속 2단 조판 샘플
date: 2026-12-19
---

## 개요

본 문서는 `--layout academic`의 연속 2단 조판을 보여 주는 가상의 연구 요약이다. 제목과 개요만 전체 폭으로 놓이고, 본문 전체는 왼쪽 단에서 오른쪽 단으로, 다음 쪽으로 이어진다. 표·도표·수식은 모두 한 단 폭에 맞춰 만들어지며, 마지막 쪽의 두 단만 균형을 맞춘다. 모든 수치는 가상이다. This overview is deliberately long enough to wrap over several lines so that the height of the title block must be measured, not assumed.

## 1. 서론

기존 연구는 응답 정확도를 단일 점수로 보고했지만, 운영 환경에서는 확신도(confidence)와 실제 정확도의 어긋남이 더 큰 비용을 만든다. 본 연구는 이 어긋남을 구간별로 나누어 측정하고, 그 결과를 검수 인력 배치에 연결하는 절차를 제안한다.

데이터는 가상의 고객 문의 12,000건으로 구성했으며, 각 문의에는 두 명의 검수자가 독립적으로 판정을 붙였다. 판정이 갈린 경우 세 번째 검수자가 결정했고, 이 과정의 일치도는 Cohen's kappa로 보고한다.

We evaluate three routing policies under identical review capacity. The first routes by raw confidence, the second by calibrated confidence, and the third adds a cost term for escalation. 세 정책 모두 같은 검수 용량을 가정한다.

결과적으로 보정된 확신도를 쓰는 정책이 검수 건수를 늘리지 않고도 오류 유출을 줄였다. 다만 소수 범주에서는 표본이 적어 구간 추정이 불안정했으므로, 해당 범주는 별도 표로 분리해 보고한다.

### 1.1 연구 질문

- 확신도 보정이 검수 인력 배치에 얼마나 영향을 주는가
- 소수 범주에서 구간 추정은 어디까지 믿을 수 있는가
- 검수 용량을 고정했을 때 오류 유출은 어떻게 달라지는가

데이터는 가상의 고객 문의 12,000건으로 구성했으며, 각 문의에는 두 명의 검수자가 독립적으로 판정을 붙였다. 판정이 갈린 경우 세 번째 검수자가 결정했고, 이 과정의 일치도는 Cohen's kappa로 보고한다.

We evaluate three routing policies under identical review capacity. The first routes by raw confidence, the second by calibrated confidence, and the third adds a cost term for escalation. 세 정책 모두 같은 검수 용량을 가정한다.

결과적으로 보정된 확신도를 쓰는 정책이 검수 건수를 늘리지 않고도 오류 유출을 줄였다. 다만 소수 범주에서는 표본이 적어 구간 추정이 불안정했으므로, 해당 범주는 별도 표로 분리해 보고한다.

## 2. 방법

We evaluate three routing policies under identical review capacity. The first routes by raw confidence, the second by calibrated confidence, and the third adds a cost term for escalation. 세 정책 모두 같은 검수 용량을 가정한다.

결과적으로 보정된 확신도를 쓰는 정책이 검수 건수를 늘리지 않고도 오류 유출을 줄였다. 다만 소수 범주에서는 표본이 적어 구간 추정이 불안정했으므로, 해당 범주는 별도 표로 분리해 보고한다.

기존 연구는 응답 정확도를 단일 점수로 보고했지만, 운영 환경에서는 확신도(confidence)와 실제 정확도의 어긋남이 더 큰 비용을 만든다. 본 연구는 이 어긋남을 구간별로 나누어 측정하고, 그 결과를 검수 인력 배치에 연결하는 절차를 제안한다.

데이터는 가상의 고객 문의 12,000건으로 구성했으며, 각 문의에는 두 명의 검수자가 독립적으로 판정을 붙였다. 판정이 갈린 경우 세 번째 검수자가 결정했고, 이 과정의 일치도는 Cohen's kappa로 보고한다.

### 2.1 지표 정의

보정 오차 ECE는 구간별 정확도와 확신도의 차이를 가중합한 값이다.

$$
ECE=\sum_{b=1}^{B}\frac{n_b}{N}\left|acc(b)-conf(b)\right|
$$

아래 식은 한 단 폭을 넘기 때문에 작성자가 의미 단위(항별)로 나누어 두 식으로 쓴다.

$$
y_{1}=a_{1}x_{1}+a_{2}x_{2}+a_{3}x_{3}+a_{4}x_{4}
$$

$$
y_{2}=a_{5}x_{5}+a_{6}x_{6}+a_{7}x_{7}+\sum_{k=1}^{K}\frac{b_k}{c_k}
$$

결과적으로 보정된 확신도를 쓰는 정책이 검수 건수를 늘리지 않고도 오류 유출을 줄였다. 다만 소수 범주에서는 표본이 적어 구간 추정이 불안정했으므로, 해당 범주는 별도 표로 분리해 보고한다.

기존 연구는 응답 정확도를 단일 점수로 보고했지만, 운영 환경에서는 확신도(confidence)와 실제 정확도의 어긋남이 더 큰 비용을 만든다. 본 연구는 이 어긋남을 구간별로 나누어 측정하고, 그 결과를 검수 인력 배치에 연결하는 절차를 제안한다.

## 3. 파이프라인

기존 연구는 응답 정확도를 단일 점수로 보고했지만, 운영 환경에서는 확신도(confidence)와 실제 정확도의 어긋남이 더 큰 비용을 만든다. 본 연구는 이 어긋남을 구간별로 나누어 측정하고, 그 결과를 검수 인력 배치에 연결하는 절차를 제안한다.

데이터는 가상의 고객 문의 12,000건으로 구성했으며, 각 문의에는 두 명의 검수자가 독립적으로 판정을 붙였다. 판정이 갈린 경우 세 번째 검수자가 결정했고, 이 과정의 일치도는 Cohen's kappa로 보고한다.

```diagram steps
검수 입력 | 문의 12,000건
확신도 보정 | 구간 10개
라우팅 | 정책 3종
검수 | 용량 고정
```

We evaluate three routing policies under identical review capacity. The first routes by raw confidence, the second by calibrated confidence, and the third adds a cost term for escalation. 세 정책 모두 같은 검수 용량을 가정한다.

결과적으로 보정된 확신도를 쓰는 정책이 검수 건수를 늘리지 않고도 오류 유출을 줄였다. 다만 소수 범주에서는 표본이 적어 구간 추정이 불안정했으므로, 해당 범주는 별도 표로 분리해 보고한다.

기존 연구는 응답 정확도를 단일 점수로 보고했지만, 운영 환경에서는 확신도(confidence)와 실제 정확도의 어긋남이 더 큰 비용을 만든다. 본 연구는 이 어긋남을 구간별로 나누어 측정하고, 그 결과를 검수 인력 배치에 연결하는 절차를 제안한다.

## 4. 결과

데이터는 가상의 고객 문의 12,000건으로 구성했으며, 각 문의에는 두 명의 검수자가 독립적으로 판정을 붙였다. 판정이 갈린 경우 세 번째 검수자가 결정했고, 이 과정의 일치도는 Cohen's kappa로 보고한다.

We evaluate three routing policies under identical review capacity. The first routes by raw confidence, the second by calibrated confidence, and the third adds a cost term for escalation. 세 정책 모두 같은 검수 용량을 가정한다.

결과적으로 보정된 확신도를 쓰는 정책이 검수 건수를 늘리지 않고도 오류 유출을 줄였다. 다만 소수 범주에서는 표본이 적어 구간 추정이 불안정했으므로, 해당 범주는 별도 표로 분리해 보고한다.

| 정책 | 검수 건수 | 오류 유출 | ECE | 비고 |
|:---|---:|---:|---:|:---|
| 원 확신도 | 1,200 | 4.1% | 0.081 | 기준 |
| 보정 확신도 | 1,200 | 2.9% | 0.034 | 제안 |
| 보정 + 비용항 | 1,180 | 2.7% | 0.036 | 제안 |

### 4.1 소수 범주

표본이 적은 범주는 아래 막대 차트로 따로 보고한다. 차트는 한 단 폭에서 라벨과 막대 영역을 다시 측정해 그려진다.

```diagram bar label=88%
eyebrow: CALIBRATION GAP
unit: %p
- 문서 요약 | -5
- 환불 판단 | 12
- 복합 문의 | 25 *
caption: 범주별 보정 오차 (가상 데이터)
```

기존 연구는 응답 정확도를 단일 점수로 보고했지만, 운영 환경에서는 확신도(confidence)와 실제 정확도의 어긋남이 더 큰 비용을 만든다. 본 연구는 이 어긋남을 구간별로 나누어 측정하고, 그 결과를 검수 인력 배치에 연결하는 절차를 제안한다.

데이터는 가상의 고객 문의 12,000건으로 구성했으며, 각 문의에는 두 명의 검수자가 독립적으로 판정을 붙였다. 판정이 갈린 경우 세 번째 검수자가 결정했고, 이 과정의 일치도는 Cohen's kappa로 보고한다.

We evaluate three routing policies under identical review capacity. The first routes by raw confidence, the second by calibrated confidence, and the third adds a cost term for escalation. 세 정책 모두 같은 검수 용량을 가정한다.

결과적으로 보정된 확신도를 쓰는 정책이 검수 건수를 늘리지 않고도 오류 유출을 줄였다. 다만 소수 범주에서는 표본이 적어 구간 추정이 불안정했으므로, 해당 범주는 별도 표로 분리해 보고한다.

## 5. 논의

데이터는 가상의 고객 문의 12,000건으로 구성했으며, 각 문의에는 두 명의 검수자가 독립적으로 판정을 붙였다. 판정이 갈린 경우 세 번째 검수자가 결정했고, 이 과정의 일치도는 Cohen's kappa로 보고한다.

We evaluate three routing policies under identical review capacity. The first routes by raw confidence, the second by calibrated confidence, and the third adds a cost term for escalation. 세 정책 모두 같은 검수 용량을 가정한다.

결과적으로 보정된 확신도를 쓰는 정책이 검수 건수를 늘리지 않고도 오류 유출을 줄였다. 다만 소수 범주에서는 표본이 적어 구간 추정이 불안정했으므로, 해당 범주는 별도 표로 분리해 보고한다.

기존 연구는 응답 정확도를 단일 점수로 보고했지만, 운영 환경에서는 확신도(confidence)와 실제 정확도의 어긋남이 더 큰 비용을 만든다. 본 연구는 이 어긋남을 구간별로 나누어 측정하고, 그 결과를 검수 인력 배치에 연결하는 절차를 제안한다.

결과적으로 보정된 확신도를 쓰는 정책이 검수 건수를 늘리지 않고도 오류 유출을 줄였다. 다만 소수 범주에서는 표본이 적어 구간 추정이 불안정했으므로, 해당 범주는 별도 표로 분리해 보고한다.

기존 연구는 응답 정확도를 단일 점수로 보고했지만, 운영 환경에서는 확신도(confidence)와 실제 정확도의 어긋남이 더 큰 비용을 만든다. 본 연구는 이 어긋남을 구간별로 나누어 측정하고, 그 결과를 검수 인력 배치에 연결하는 절차를 제안한다.

데이터는 가상의 고객 문의 12,000건으로 구성했으며, 각 문의에는 두 명의 검수자가 독립적으로 판정을 붙였다. 판정이 갈린 경우 세 번째 검수자가 결정했고, 이 과정의 일치도는 Cohen's kappa로 보고한다.

## 6. 결론

기존 연구는 응답 정확도를 단일 점수로 보고했지만, 운영 환경에서는 확신도(confidence)와 실제 정확도의 어긋남이 더 큰 비용을 만든다. 본 연구는 이 어긋남을 구간별로 나누어 측정하고, 그 결과를 검수 인력 배치에 연결하는 절차를 제안한다.

데이터는 가상의 고객 문의 12,000건으로 구성했으며, 각 문의에는 두 명의 검수자가 독립적으로 판정을 붙였다. 판정이 갈린 경우 세 번째 검수자가 결정했고, 이 과정의 일치도는 Cohen's kappa로 보고한다.
