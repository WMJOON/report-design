---
eyebrow: REPORT-DESIGN | PROCESS SLIDES | DEMO ONLY
title: process 다이어그램 발표 샘플
subtitle: 가상의 조직과 가상의 출시 절차만 사용한 16:9 예시입니다.
footer_left: REPORT-DESIGN PROCESS SLIDES · 가상 데이터
footer_right: 2099.12.31
---

---

## PROCESS :: 가상 제품 출시의 담당 조직과 단계

고객 요청이 명세, 구현, 검증을 거쳐 출시되기까지 누가 무엇을 맡는지 한 장에 봅니다. 승인 게이트는 한 곳뿐이고, 명세와 코드가 담긴 자료만 단계 사이를 오갑니다.

```diagram process
eyebrow: PROCESS · 가상 제품 출시 절차
lanes: CUS=고객 | OPS=운영팀 | DEV=개발팀
steps: 요청 | 명세 | 설계 | 구현 | 검증 | 승인 | 출시
data: DOC=명세 | SRC=코드 | RPT=결과
kinds: gate=승인 게이트 @blue
- CUS | 1 | 요청 접수 | 문의→요구 | 요청 양식 | out:DOC ~Customer
- OPS | 2 | 요구 정리 | 요구→명세 | 기획 보드 | in:DOC out:DOC
- DEV | 3 | 설계 | 명세→설계 | 설계 도구 | in:DOC out:SRC *
- DEV | 4 | 구현 | 설계→코드 | 저장소 | in:SRC out:SRC
- OPS | 5 | 검증 | 코드→결과 | 시험 환경 | in:SRC out:RPT ~AiAgent
- OPS | 6 | 승인 | 결과→출시 | 승인 회의 | in:RPT ~gate
- DEV | 7 | 출시 | 승인→배포 | 배포 파이프라인 | in:RPT
- CUS,1 > OPS,2
- OPS,2 > DEV,3 | focal
- DEV,3 > DEV,4
- DEV,4 > OPS,5
- OPS,5 > OPS,6
- OPS,6 > DEV,7 | trigger
```

---

## CONCEPTS :: 개념 참조로 칠한 문의 처리 구조

노드 끝의 `~Customer`·`~AiAgent`·`~HumanAgent`는 내장 개념의 라벨과 색을 가져옵니다. 같은 색은 같은 개념입니다.

```diagram architecture
eyebrow: CONCEPTS · 개념 참조 구조도
caption: 고객은 파랑, AI 상담사는 초록, 담당자는 보라로 칠한다
- 문의 제기 | 증상을 설명 | 1,1 ~Customer
- 자동 응답 | 의도 확인 후 답변 | 2,1 ~AiAgent *
- 담당자 연결 | 사람이 이어받음 | 3,1 ~HumanAgent
- 해결 확인 | 만족 여부 확인 | 4,1 ~Customer
- 문의 제기 > 자동 응답 | 첫 발화 *
- 자동 응답 > 담당자 연결 | 판단\n불가
- 담당자 연결 > 해결 확인 | 이관
```
