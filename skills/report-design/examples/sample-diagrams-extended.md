---
eyebrow: REPORT-DESIGN | EXTENDED NATIVE DIAGRAMS | DEMO ONLY
title: 확장 네이티브 다이어그램 8종 샘플
subtitle: 가상의 조직과 가상의 일정만 사용한 예시입니다.
footer_left: REPORT-DESIGN DIAGRAMS DEMO · 가상 데이터
footer_right: 2099.12.31
---

---

## TIMELINE :: 가상 서비스의 출시 마일스톤

```diagram timeline
eyebrow: MILESTONES · 가상 출시 일정
- 2099 Q1 | 문제 정의 | 사용자 인터뷰 12건으로 범위 확정
- 2099 Q2 | 시제품 | 핵심 흐름 2개를 내부 시험
- 2099 Q3 | 공개 베타 | 가상 고객 30곳에 배포 *
- 2099 Q4 | 정식 출시 | 요금제와 지원 체계 공개
```

---

## GANTT :: 분기 안의 작업 기간 배치

```diagram gantt
eyebrow: SCHEDULE · 가상 프로젝트 6주 계획
columns: 1주 | 2주 | 3주 | 4주 | 5주 | 6주
- 요구사항 정리 | 1-2
- 화면 설계 | 2-3
- 핵심 기능 개발 | 3-5 *
- 품질 점검 | 5-6
- 공개 준비 | 6
```

---

## QUADRANT :: 영향도와 노력으로 나눈 과제 배치

```diagram quadrant
eyebrow: PRIORITY MAP · 가상 과제 8건
x: 노력 낮음 | 노력 높음
y: 영향 낮음 | 영향 높음
quadrants: 바로 실행 | 계획 수립 | 틈새 처리 | 보류
- 검색 속도 개선 | tl *
- 알림 문구 정리 | tl
- 결제 흐름 재설계 | tr
- 데이터 이전 | tr
- 도움말 보강 | bl
- 아이콘 정비 | bl
- 다국어 전면 지원 | br
```

---

## COMPARE :: 세 가지 대안의 기준별 비교

```diagram compare
eyebrow: OPTIONS · 가상 저장소 구성안
criteria: 초기 비용 | 운영 부담 | 확장성 | 전환 위험
- A안 · 단일 서버 | 가장 낮음 | 수동 백업 필요 | 제한적 | 낮음
- B안 · 관리형 서비스 | 중간 | 자동 백업 제공 | 높음 | 중간 *
- C안 · 분산 클러스터 | 높음 | 전담 인력 필요 | 매우 높음 | 높음
```

---

## TREE :: 가상 조직의 3단계 구성

```diagram tree
eyebrow: ORG CHART · 가상 조직 구조
- 가상 사업부 | 전체 방향과 예산
  - 제품팀 | 기획과 디자인
    - 기획 파트
    - 디자인 파트
  - 개발팀 | 서비스 구현 *
    - 서버 파트
    - 앱 파트
  - 운영팀 | 고객 지원
    - 지원 파트
```

---

## FUNNEL :: 가상 가입 흐름의 단계별 전환

```diagram funnel
eyebrow: CONVERSION · 가상 가입 퍼널
- 방문 | 10,000 | 광고와 검색으로 들어온 가상 방문자
- 관심 | 3,200 | 요금 안내 페이지까지 이동
- 가입 | 900 | 무료 체험 계정 생성 *
- 결제 | 210 | 유료 요금제로 전환
```

---

## PYRAMID :: 가상 학습 체계의 단계

```diagram pyramid
eyebrow: CAPABILITY · 가상 역량 단계
- 전문화 | 소수 인원이 새 방법을 설계
- 응용 | 팀 과제에 직접 적용 *
- 이해 | 개념과 사례를 설명할 수 있음
- 기초 | 전원이 공통 용어를 익힘
```

---

## VENN :: 세 역량이 겹치는 영역

```diagram venn
eyebrow: OVERLAP · 가상 역할 정의
center: 제품 리더
- 사용자 이해 | 인터뷰와 관찰로 문제를 찾음
- 기술 이해 | 구현 비용과 제약을 판단 *
- 사업 이해 | 수익 구조와 우선순위를 판단
```
