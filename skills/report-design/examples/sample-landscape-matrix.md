---
title: 주문·회원 요청 처리 매트릭스
subtitle: diagram matrix 예시 (가상 데이터)
---

## 요청 유형 × 주문 상태 대응표

행은 고객 요청 유형, 열은 주문 처리 단계입니다. 칸에는 그 상태에서의 대응을 값 칩으로 표시하고, 칸 오른쪽 아래에 참조 절 번호를 붙였습니다. 해당 없는 칸은 비워 둡니다.

```diagram matrix
eyebrow: 요청 유형별 상태 대응(가상 데이터)
caption: 칩 색은 대응 종류, 괄호 안 숫자는 그 값을 쓴 칸 수. 빈 칸은 해당 없음
cols: 입금 확인 | 포장 | 출고 | 수령 | 확정
values: OK=바로 처리 @green | CHK=조건 확인 후 처리 @amber | AGT=담당자 연결 @violet | ALT=처리 경로 변경: 다른 메뉴 안내 @rose | TBD=[정책 검토 중]
row: R1 | 주문 상태 조회 | shop.purchase.track_view
row: R2 | 주문 취소 | shop.purchase.void_ask
row: R3 | 배송지 변경 | shop.shipto.addr_update
row: R4 | 결제 수단 변경 | shop.pay.means_swap
row: R5 | 반품 신청 | shop.aftersale.sendback_ask
row: R6 | 교환 신청 | shop.aftersale.swap_ask
row: R7 | 환불 계좌 변경 | shop.aftersale.payback_acct_edit
row: R8 | 회원 등급 문의 | club.tier.ask
row: R9 | 적립금 사용 취소 | club.mileage.undo_spend
row: R10 | 쿠폰 재발급 | club.voucher.resend
row: R11 | 영수증 재발행 | shop.pay.slip_resend
row: R12 | 탈퇴 요청 | club.profile.close
- R1 | 1 | OK | A-1-1
- R1 | 3 | OK | A-1-1
- R1 | 5 | OK | A-1-1
- R2 | 1 | OK | A-2-1
- R2 | 2 | CHK, AGT | A-2-1
- R2 | 3 | ALT | A-2-2
- R3 | 1 | OK | A-3-1
- R3 | 2 | CHK | A-3-1
- R3 | 3 | AGT, TBD | A-3-2
- R4 | 1 | CHK | B-1-1
- R4 | 2 | AGT | B-1-1
- R5 | 4 | OK | C-1-1
- R5 | 5 | ALT | C-1-2
- R6 | 4 | CHK, AGT | C-2-1
- R6 | 5 | TBD, AGT, ALT | C-2-1
- R7 | 4 | CHK | C-3-1
- R7 | 5 | AGT | C-3-1
- R8 | 1 | OK | D-1-1
- R8 | 5 | OK | D-1-1
- R9 | 1 | CHK | D-2-1
- R9 | 5 | TBD | D-2-2
- R10 | 2 | AGT | D-3-1
- R11 | 4 | OK | B-2-1
- R11 | 5 | OK | B-2-1
- R12 | 1 | ALT | D-4-1
- R12 | 5 | CHK, AGT | D-4-1
```
