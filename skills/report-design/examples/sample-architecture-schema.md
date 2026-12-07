---
title: 구조도·스키마 예시
subtitle: diagram architecture / diagram schema 블록 예시(가상의 주문 서비스)
---

## 현재 구조

가상의 주문 서비스입니다. 영역과 연결이 본문 글자 크기로 그려집니다.

```diagram architecture
eyebrow: CURRENT STATE · 주문 처리 구조
caption: 주문 요청이 API를 거쳐 처리 영역과 외부 시스템으로 이어진다
- group 처리 영역 | 2 *
- group 외부 시스템 | 3
- 고객 앱 | 주문 요청 | 1,1
- 주문 API | 요청 검증·라우팅 | 2,1 *
- 결제 처리 | 승인·취소 | 2,2
- 재고 시스템 | 재고 확인 | 3,1
- 배송 시스템 | 출고 접수 | 3,2
- 고객 앱 > 주문 API | 주문 *
- 주문 API > 재고 시스템 | 조회
- 주문 API > 결제 처리 | 결제
- 결제 처리 > 배송 시스템 | 출고
- 결제 처리 > 고객 앱 | 결과 ~dashed
```

## 데이터 구조

```diagram schema
eyebrow: SCHEMA · 주문 데이터 구조
frame: 정본 TTL · SHACL 검증
legend: 테이블 | 정본 범위 | 제약 | 참조 | 삭제가 전파되는 참조
- table 고객 | public | 1,1
  - id | PK | uuid
  - email | UQ | text
- table 주문 | public | 2,1 *
  - id | PK | uuid
  - customer_id | FK | uuid
  - status | NN | text
  - + 인덱스 2개
- table 주문 품목 | public | 2,2
  - order_id | FK | uuid
  - qty | NN | integer
- 주문 > 고객 | 고객 참조
- 주문 품목 > 주문 | 삭제 전파 *
```

<!-- pagebreak -->

## 종류 표식과 범례

노드 줄 끝에 `~종류`를 붙이면 `kinds:` 선언에 맞춰 칠하고, 그림 아래에 범례가 자동으로 붙습니다. 가상의 상담 흐름입니다. 화살표 라벨 안에 백슬래시와 n을 쓰면 줄이 바뀝니다(최대 2줄).

```diagram architecture
eyebrow: DIALOGUE FLOW · 가상 상담 화행 흐름
caption: 고객 화행과 AI 상담사 화행이 번갈아 이어지고, 정보가 부족하면 되묻는다
kinds: customer=고객 화행 | ai=AI 상담사 화행
- group 고객 쪽 | 1
- group 상담 처리 | 2-3 *
- 문의 제기 | 사용 중 불편을 설명 | 1,1 ~customer
- 추가 설명 | 증상과 시점을 보충 | 1,2 ~customer
- 의도 확인 | 문의 유형을 되묻는다 | 2,1 ~ai *
- 해결 안내 | 단계별 조치를 제시 | 2,2 ~ai
- 접수 확인 | 처리 번호를 안내 | 3,1 ~ai
- 상담 종료 | 해결 여부를 확인 | 3,2 ~customer
- 문의 제기 > 의도 확인 | 첫 발화 *
- 의도 확인 > 추가 설명 | 정보가 부족하면\n되묻기 ~dashed
- 추가 설명 > 해결 안내 | 보충 완료
- 해결 안내 > 접수 확인 | 해결 안 되면\n담당자 연결
- 해결 안내 > 상담 종료 | 해결됨
```
