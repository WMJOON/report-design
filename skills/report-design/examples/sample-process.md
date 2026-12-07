---
eyebrow: REPORT-DESIGN | PROCESS | DEMO ONLY
title: process 다이어그램 샘플
subtitle: 가상의 조직과 가상의 업무만 사용한 예시입니다.
footer_left: REPORT-DESIGN PROCESS DEMO · 가상 데이터
footer_right: 2099.12.31
---

---

## 주문 처리의 담당 조직과 데이터

가상의 주문 처리 흐름입니다. 단계마다 누가 무엇을 하고, 어떤 데이터가 들어와 나가는지 한 장에 봅니다.

```diagram process
eyebrow: PROCESS · 가상 주문 처리
caption: 검수 단계 두 곳을 지나 출고되고, 출고가 결제 확인을 실행시키는 연결은 점선으로 표시한다
lanes: CUS=고객 | OPS=운영팀 | FIN=재무
steps: 주문 | 확인 | 배정* | 포장 | 결제 | 종료
data: DB=기록 | LS=작업목록 | FL=문서 | TB=거래표
kinds: gate=검수 단계 @blue
- CUS | 1 | 주문 접수 | 장바구니→주문 | 쇼핑몰 | out:DB
- OPS | 2 | 주문 확인 | 주문→승인 | 지원 데스크 | in:DB out:DB ~gate
- OPS | 3 | 재고 배정 | 승인→피킹표 | 재고 시스템 | in:DB out:LS *
- OPS | 4 | 포장 | 피킹→출고 | 포장대 | in:LS out:FL
- FIN | 5 | 결제 확인 | 출고→청구 | 결제 게이트 | in:FL out:TB ~gate
- CUS | 6 | 수령 | 청구→종료 | 앱 | in:TB
- CUS,1 > OPS,2
- OPS,2 > OPS,3 | focal
- OPS,3 > OPS,4
- OPS,4 > FIN,5 | trigger
- FIN,5 > CUS,6
```

<!-- pagebreak -->

## 개념 참조로 칠한 상담 처리

가상의 상담 흐름입니다. 노드 끝의 `~Customer`·`~AiAgent`·`~HumanAgent`는 스킬에 내장된 개념에서 라벨과 색을 가져옵니다.

```diagram process
eyebrow: PROCESS · 가상 상담 처리
lanes: CUS=고객 | BOT=AI 상담 | AGT=담당자
steps: 문의 | 분류 | 답변 | 이관 | 종료
data: TX=대화 | KB=지식 | CS=상담건
- CUS | 1 | 문의 입력 | 증상 설명 | 챗 창 | out:TX ~Customer
- BOT | 2 | 의도 분류 | 문의→유형 | 분류 모델 | in:TX out:TX ~AiAgent
- BOT | 3 | 답변 생성 | 유형→답변 | 지식 검색 | in:TX out:KB ~AiAgent *
- AGT | 4 | 이관 처리 | 답변 불가 건 | 상담 도구 | in:KB out:CS ~HumanAgent
- CUS | 5 | 해결 확인 | 만족 여부 | 설문 | in:CS ~Customer
- CUS,1 > BOT,2
- BOT,2 > BOT,3 | focal
- BOT,3 > AGT,4
- AGT,4 > CUS,5
```
