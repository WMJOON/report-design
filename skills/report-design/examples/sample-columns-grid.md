---
eyebrow: REPORT-DESIGN | COLUMN GRID | DEMO ONLY
title: 칼럼 그리드 발표 샘플
subtitle: 가상의 서비스 분류와 절차만 사용한 16:9 예시입니다. 왼쪽 4칸 설명, 오른쪽 6칸 그림, 칼럼 박스 없음(그림 프레임은 유지).
footer_left: REPORT-DESIGN COLUMN GRID · 가상 데이터
footer_right: 2099.12.31
---
---

## TREE 5×3 · 왼쪽 3칸 + 오른쪽 7칸

````columns 2 3/7 bare=all
- 모든 항목은 가상의 예시입니다
- 왼쪽은 설명과 불릿
- 오른쪽은 그림이나 표
|||
```diagram tree
eyebrow: TREE · 가상 서비스 분류 체계
- 가상 서비스 | 전체 분류의 최상위
  - 주문 | 주문 흐름
    - 주문 조회
    - 주문 취소
    - 주문 변경
  - 배송 | 배송 흐름 *
    - 배송 조회
    - 배송지 변경
    - 배송 지연
  - 결제 | 결제 수단
    - 결제 수단 변경
    - 결제 오류
    - 영수증 발행
  - 회원 | 회원 정보
    - 정보 수정
    - 등급 문의
    - 탈퇴 요청
  - 혜택 | 쿠폰과 적립금
    - 쿠폰 재발급
    - 적립금 사용
    - 소멸 문의
```
````
---

## PROCESS 4 레인

````columns 2 4/6 bare=all
- 모든 항목은 가상의 예시입니다
- 왼쪽은 설명과 불릿
- 오른쪽은 그림이나 표
|||
```diagram process
eyebrow: PROCESS · 가상 4 레인
lanes: CUS=고객 | OPS=운영팀 | DEV=개발팀 | QA=품질팀
steps: 요청 | 명세 | 설계 | 구현 | 검증 | 승인 | 출시
data: DOC=명세 | SRC=코드 | RPT=결과
- CUS | 1 | 요청 접수 | 문의→요구 | 요청 양식 | out:DOC
- OPS | 2 | 요구 정리 | 요구→명세 | 기획 보드 | in:DOC out:DOC
- DEV | 3 | 설계 | 명세→설계 | 설계 도구 | in:DOC out:SRC *
- DEV | 4 | 구현 | 설계→코드 | 저장소 | in:SRC out:SRC
- QA | 5 | 검증 | 코드→결과 | 시험 환경 | in:SRC out:RPT
- OPS | 6 | 승인 | 결과→출시 | 승인 회의 | in:RPT
- DEV | 7 | 출시 | 승인→배포 | 배포 도구 | in:RPT
- CUS,1 > OPS,2
- OPS,2 > DEV,3 | focal
- DEV,3 > DEV,4
- DEV,4 > QA,5
- QA,5 > OPS,6
- OPS,6 > DEV,7 | trigger
```
````
---

## MATRIX 10×6

````columns 2 4/6 bare=all
- 모든 항목은 가상의 예시입니다
- 왼쪽은 설명과 불릿
- 오른쪽은 그림이나 표
|||
```diagram matrix
eyebrow: MATRIX · 가상 10행 6열
caption: 칩 색은 대응 종류
cols: 접수 | 확인 | 처리 | 검수 | 안내 | 종료
values: OK=바로 처리 @green | CHK=조건 확인 @amber | AGT=담당자 연결 @violet
row: R1 | 주문 조회 | shop.order.view
row: R2 | 주문 취소 | shop.order.cancel
row: R3 | 배송지 변경 | shop.ship.addr
row: R4 | 결제 변경 | shop.pay.swap
row: R5 | 반품 신청 | shop.after.return
row: R6 | 교환 신청 | shop.after.swap
row: R7 | 환불 계좌 | shop.after.acct
row: R8 | 등급 문의 | club.tier.ask
row: R9 | 쿠폰 발급 | club.coupon.send
row: R10 | 탈퇴 요청 | club.profile.close
- R1 | 1 | OK
- R1 | 6 | OK
- R2 | 2 | CHK, AGT
- R3 | 3 | OK
- R4 | 4 | CHK
- R5 | 5 | AGT
- R6 | 1 | CHK, AGT
- R7 | 2 | OK
- R8 | 6 | OK
- R9 | 3 | CHK
- R10 | 4 | AGT
```
````
---

## ARCH 12 노드

````columns 2 4/6 bare=all
- 모든 항목은 가상의 예시입니다
- 왼쪽은 설명과 불릿
- 오른쪽은 그림이나 표
|||
```diagram architecture
eyebrow: ARCHITECTURE · 가상 12개 노드
- 접수 | 문의 수신 | 1,1
- 분류 | 유형 판별 | 2,1
- 인증 | 본인 확인 | 3,1
- 조회 | 정보 조회 | 4,1
- 정책 | 규칙 확인 | 1,2
- 승인 | 담당 승인 | 2,2 *
- 처리 | 요청 반영 | 3,2
- 알림 | 결과 안내 | 4,2
- 기록 | 이력 저장 | 1,3
- 집계 | 통계 계산 | 2,3
- 감사 | 점검 | 3,3
- 보관 | 장기 저장 | 4,3
- 접수 > 분류
- 분류 > 인증
- 인증 > 조회
- 정책 > 승인
- 승인 > 처리
- 처리 > 알림
- 기록 > 집계
- 집계 > 감사
- 감사 > 보관
```
````

---

## ARCH · 긴 노드 글

````columns 2 4/6 bare=all
- 모든 항목은 가상의 예시입니다
- 노드 제목은 두 줄까지, 부제는 세 줄까지 들어갑니다
|||
```diagram architecture
eyebrow: ARCHITECTURE · 가상 발화 처리
- 발화 수신 | 사용자 한 줄을 받아 정리합니다 | 1,1
- 의도·화행·감정·주제 판단 | 발화마다 의도, 화행, 감정, 주제를 한 번에 판단합니다 | 2,1 *
- 근거 조회 | 가상 지식 저장소에서 찾기 | 3,1
- 응답 생성 | 판단과 근거로 답 만들기 | 4,1
- 정책 점검 | 금지 표현과 범위 확인 | 1,2
- 전달 | 채널별 형식으로 보내기 | 2,2
- 기록 | 처리 이력을 남깁니다 | 3,2
- 평가 | 응답 품질 표본 점검 | 4,2
- 발화 수신 > 의도·화행·감정·주제 판단
- 의도·화행·감정·주제 판단 > 근거 조회
- 근거 조회 > 응답 생성
- 정책 점검 > 전달
- 전달 > 기록
- 기록 > 평가
```
````

---

## TREE · 프레임 없이

````columns 2 4/6 bare=all frame=none
- 모든 항목은 가상의 예시입니다
- frame=none은 그림의 회색 프레임까지 없앱니다
|||
```diagram tree
- 가상 서비스 | 전체 분류의 최상위
  - 주문 | 주문 흐름 *
    - 주문 조회
    - 주문 취소
  - 배송 | 배송 흐름
    - 배송 조회
    - 배송 지연
  - 결제 | 결제 수단
    - 결제 수단 변경
    - 결제 오류
```
````
