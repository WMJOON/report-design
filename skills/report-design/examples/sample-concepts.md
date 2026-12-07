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
