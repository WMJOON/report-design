---
title: 개념으로 색 지정하기
subtitle: 개념 TTL을 가리키는 ~이름 참조 예시(가상의 상담 흐름)
concepts: ./sample-concepts.ttl
---

## 개념 참조

노드 끝의 `~Customer`는 개념 TTL(`concepts:` 줄이 가리키는 파일)에서 라벨과 색을 가져옵니다. 파일에 없는 이름은 스킬에 내장된 개념(`~HumanAgent` 등)에서 찾고, 범례에는 그림에서 쓴 개념만 나옵니다.

```diagram architecture
eyebrow: CONCEPTS · 개념 참조
caption: 고객·AI 상담사·에스컬레이션은 프로젝트 파일에서, 담당자는 내장 개념에서 온다
- 문의 제기 | 증상을 설명 | 1,1 ~Customer
- 의도 확인 | 문의 유형을 되묻는다 | 2,1 ~AiAgent *
- 한도 초과 | 정책 밖 요청 | 3,1 ~Escalation
- 담당자 연결 | 사람이 이어받음 | 4,1 ~HumanAgent
- 문의 제기 > 의도 확인 | 첫 발화 *
- 의도 확인 > 한도 초과 | 판단\n불가
- 한도 초과 > 담당자 연결 | 이관
```

## 종류 표시 방식 (`kind-style`)

같은 구조를 세 가지로 그립니다. 기본 `full`은 면색·선 모양·줄무늬로, `chip`은 흰 카드와 노드 위쪽의 짧은 코드 칩으로, `band`는 흰 카드와 왼쪽의 굵은 띠(종류마다 줄 수가 다름)로 종류를 나타냅니다. 칩 글자는 `kinds:` 줄 끝의 `:CUS`(최대 4자)나 개념 TTL의 `rd:chipLabel`에서 오고, 없으면 종류 이름 앞 세 글자입니다. 색을 지정한 종류는 첫 번째여도 면색을 칠하고, `@#EADCF8`처럼 hex를 쓰면 같은 색조의 진한 선·띠가 자동으로 만들어집니다.

```diagram architecture
eyebrow: KIND-STYLE · full(기본)
kinds: customer=고객 화행 @blue :CUS | ai=AI 상담사 화행 @green :AI | human=상담사 행동 @#EADCF8 :HUM
- 문의 제기 | 증상을 설명 | 1,1 ~customer
- 자동 응답 | 의도 확인 후 답변 | 2,1 ~ai *
- 담당자 연결 | 사람이 이어받음 | 3,1 ~human
- 문의 제기 > 자동 응답 | 첫 발화
- 자동 응답 > 담당자 연결 | 판단\n불가
```

```diagram architecture
eyebrow: KIND-STYLE · chip
kind-style: chip
kinds: customer=고객 화행 @blue :CUS | ai=AI 상담사 화행 @green :AI | human=상담사 행동 @#EADCF8 :HUM
- 문의 제기 | 증상을 설명 | 1,1 ~customer
- 자동 응답 | 의도 확인 후 답변 | 2,1 ~ai *
- 담당자 연결 | 사람이 이어받음 | 3,1 ~human
- 문의 제기 > 자동 응답 | 첫 발화
- 자동 응답 > 담당자 연결 | 판단\n불가
```

```diagram architecture
eyebrow: KIND-STYLE · band
kind-style: band
kinds: customer=고객 화행 @blue :CUS | ai=AI 상담사 화행 @green :AI | human=상담사 행동 @#EADCF8 :HUM
- 문의 제기 | 증상을 설명 | 1,1 ~customer
- 자동 응답 | 의도 확인 후 답변 | 2,1 ~ai *
- 담당자 연결 | 사람이 이어받음 | 3,1 ~human
- 문의 제기 > 자동 응답 | 첫 발화
- 자동 응답 > 담당자 연결 | 판단\n불가
```
