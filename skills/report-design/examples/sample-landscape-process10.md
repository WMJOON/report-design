---
eyebrow: LANDSCAPE PROCESS SAMPLE | 2099-Q4 | DEMO ONLY
title: 가로 A4 process 10단계 예시
subtitle: 가상의 업무와 가상의 분기만 사용한 예시입니다.
footer_left: LANDSCAPE PROCESS · 가상 데이터
footer_right: 2099.12.31
---

## 1. 교환 처리 흐름 (레인 3개 · 단계 10개)

가로 A4는 단계를 10개까지 그립니다. 레인이 다른 카드가 같은 단계 열을 쓰고, 화살표는 카드를 피해 돌아가며, 같은 카드로 모이는 화살표는 도착 직전에 합쳐집니다.

```diagram process
eyebrow: PROCESS · 가상 교환 처리
lanes: BIZ=업무 @blue | BRN=분기 @amber | SWT=전환 @teal
steps: 접수 | 확인 | 조회 | 판정 | 검수 | 안내 | 준비 | 이관 | 처리 | 종료
kinds: gate=검수 게이트 @violet :GATE
kind-style: chip
- BIZ | 1 | 교환 접수 | 고객 요청 수신 | 
- BIZ | 2 | 주문 확인 | 주문 조회\n상태 확인 | 
- BIZ | 3 | 사유 확인 | 교환 사유 |
- BRN | 3 | 단순 변심 | 반품비 안내 |
- BRN | 4 | 불량 접수 | 사진 요청 |
- BIZ | 5 | 검수 | 상태 점검 | | ~gate
- BRN | 6 | 준비 중 | 재고 확인 |
- BIZ | 7 | 교환 안내 | 일정 안내 |
- SWT | 7 | 상담 이관 | 담당자 연결 |
- BIZ | 9 | 처리 완료 | 결과 통보 |
- SWT | 10 | 종료 | 상담 종료
- BIZ,1 > BIZ,2
- BIZ,2 > BIZ,3
- BIZ,3 > BRN,3
- BIZ,3 > BRN,4
- BRN,4 > BIZ,5
- BIZ,5 > SWT,7
- BRN,6 > BIZ,7
- BIZ,7 > SWT,7
- SWT,7 > BIZ,9
- BIZ,9 > SWT,10
```
