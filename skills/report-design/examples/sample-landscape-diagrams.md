---
eyebrow: LANDSCAPE DIAGRAMS SAMPLE | 2099-Q4 | DEMO ONLY
title: 가로 A4 다이어그램 예시
subtitle: 가상의 조직과 가상의 일정만 사용한 예시입니다.
footer_left: LANDSCAPE DIAGRAMS · 가상 데이터
footer_right: 2099.12.31
---

## 1. 주문 처리 흐름 (레인 3개 · 단계 8개)

고객 주문이 확인, 재고, 포장, 검수, 결제, 정산을 거쳐 수령까지 가는 흐름입니다. 가로 A4는 단계를 8개까지 그릴 수 있고, 검수 게이트는 한 곳뿐입니다. 카드 안 칩은 기본적으로 레인 코드이고 `lanes:` 줄의 `@색`으로 레인마다 칠합니다. `kind-style: chip`이면 `~종류`가 붙은 노드는 같은 자리에 종류 칩(AUTO·MAN·GATE)이 대신 나와, 같은 서비스 레인 안에서도 처리 주체가 다르게 보이고, 레인 색과 종류 색은 서로 독립입니다.

```diagram process
eyebrow: PROCESS · 가상 주문 처리
lanes: CUS=고객 @amber | SVC=서비스 @blue | OPS=운영팀 @#C8E6C9
steps: 주문 | 확인 | 재고 | 포장 | 검수 | 결제 | 정산 | 수령
data: ORD=주문 | STK=재고 | PKG=포장 | BIL=청구
kinds: auto=자동 처리 @teal :AUTO | man=담당자 처리 @rose :MAN | gate=검수 게이트 @violet :GATE
kind-style: chip
- CUS | 1 | 주문 요청 | 장바구니→주문 | 쇼핑몰 | out:ORD
- SVC | 2 | 주문 확인 | 주문→승인 | 주문 API | in:ORD out:ORD ~auto
- SVC | 3 | 재고 확인 | 승인→예약 | 재고 시스템 | in:ORD out:STK *
- OPS | 4 | 포장 | 예약→포장 | 포장대 | in:STK out:PKG ~man
- OPS | 5 | 출고 검수 | 포장→통과 | 검수대 | in:PKG out:PKG ~gate
- SVC | 6 | 결제 처리 | 검수→청구 | 결제 모듈 | in:PKG out:BIL ~auto
- SVC | 7 | 정산 | 청구→장부 | 회계 연동 | in:BIL out:BIL ~man
- CUS | 8 | 수령 | 청구→완료 | 배송 앱 | in:BIL
- CUS,1 > SVC,2
- SVC,2 > SVC,3 | focal
- SVC,3 > OPS,4
- OPS,4 > OPS,5
- OPS,5 > SVC,6 | trigger
- SVC,6 > SVC,7
- SVC,7 > CUS,8
```

<!-- pagebreak -->

## 2. 문의 처리 구조 (개념 참조)

노드 끝의 `~Customer`·`~AiAgent`·`~HumanAgent`는 내장 개념에서 라벨과 색을 가져옵니다. 같은 색은 같은 주체입니다.

```diagram architecture
eyebrow: CONCEPTS · 가상 상담 구조
caption: 고객은 파랑, AI 상담사는 초록, 담당자는 보라로 칠한다
- 문의 제기 | 증상을 설명 | 1,1 ~Customer
- 자동 응답 | 의도 확인 후 답변 | 2,1 ~AiAgent *
- 추가 질문 | 정보가 부족할 때 되묻기 | 2,2 ~AiAgent
- 담당자 연결 | 사람이 이어받음 | 3,1 ~HumanAgent
- 해결 확인 | 만족 여부 확인 | 4,1 ~Customer
- 문의 제기 > 자동 응답 | 첫 발화 *
- 자동 응답 > 추가 질문 | 정보 부족
- 자동 응답 > 담당자 연결 | 판단\n불가
- 담당자 연결 > 해결 확인 | 이관 후 답변
```

## 3. 저장소 구성안 비교

세 가지 안을 네 가지 기준으로 나란히 비교합니다. 강조한 안은 검토 회의에서 우선 논의할 후보입니다.

```diagram compare
eyebrow: OPTIONS · 가상 저장소 구성안
criteria: 초기 비용 | 운영 부담 | 확장성 | 전환 위험
- A안 · 단일 서버 | 가장 낮음 | 수동 백업 필요 | 제한적 | 낮음
- B안 · 관리형 서비스 | 중간 | 자동 백업 제공 | 높음 | 중간 *
- C안 · 분산 클러스터 | 높음 | 전담 인력 필요 | 매우 높음 | 높음
```

<!-- pagebreak -->

## 4. 출시 일정과 작업 기간

출시까지의 마일스톤과 여섯 주 작업 기간을 한 쪽에 나란히 봅니다.

```diagram timeline
eyebrow: MILESTONES · 가상 출시 일정
- 2099 Q1 | 문제 정의 | 사용자 인터뷰 12건으로 범위 확정
- 2099 Q2 | 시제품 | 핵심 흐름 2개를 내부 시험
- 2099 Q3 | 공개 베타 | 가상 고객 30곳에 배포 *
- 2099 Q4 | 정식 출시 | 요금제와 지원 체계 공개
```

```diagram gantt
eyebrow: SCHEDULE · 가상 프로젝트 6주 계획
columns: 1주 | 2주 | 3주 | 4주 | 5주 | 6주
- 요구사항 정리 | 1-2
- 화면 설계 | 2-3
- 핵심 기능 개발 | 3-5 *
- 품질 점검 | 5-6
- 공개 준비 | 6-6
```
