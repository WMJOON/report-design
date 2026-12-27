# Diagram Selection Catalog & Recipes (`diagram-design` Adaptation)

[cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design)의 에디토리얼 원칙(**목표 밀도 4/10, 그림자 없음, 다이어그램당 강조 노드 1~2개 제한, 불필요한 요소 삭제**)을 기반으로, 문서·슬라이드의 상황에 맞는 다이어그램 선택 기준과 바로 복붙할 수 있는 20가지 실전 레시피를 정리합니다.

## 1. 표(Table) vs. 다이어그램 선택 기준

다이어그램을 그리기 전에 먼저 *"표나 불릿 리스트보다 다이어그램이 독자의 이해를 더 돕는가?"*를 점검합니다.

| 전달하려는 정보 | 선택 | 이유 |
|---|---|---|
| 항목별 속성·수치·담당자 나열 (3열 이상) | Markdown 표 (`\| ... \|`) | 스캔과 비교가 가장 빠름 |
| 순서·인과·흐름이 핵심인 2~5단계 | `diagram steps` | 방향성 화살표와 단계 간 간격이 흐름을 강조 |
| 내부 고정 규약 vs 외부 변수·경계 분리 | `diagram boundary` | 영역 박스 중첩으로 책임 경계를 명확히 분리 |
| 각 단계별 산출물·게이트가 고정된 파이프라인 | `diagram pipeline` | 단계마다 `출력:` 슬롯을 정렬해 병목·승인 지점 강조 |
| 상·하위 아키텍처 계층과 의존 방향 | `diagram layers` | 수직 적층과 peer 컴포넌트를 한눈에 표현 |
| 끝나지 않고 다음 주기로 이어지는 순환 구조 | `diagram cycle` | 닫힌 루프 화살표로 반복·축적 메커니즘 전달 |
| 날짜가 붙은 주요 시점 3~6개 | `diagram timeline` | 한 축 위의 점으로 순서와 간격을 보여 줌 |
| 작업별 기간과 겹침 | `diagram gantt` | 열 눈금 위 막대로 병행·의존 구간이 드러남 |
| 두 기준(영향·노력 등)으로 항목 분류 | `diagram quadrant` | 2×2 칸과 축 라벨로 위치를 바로 읽힘 |
| 대안 2~4개를 같은 기준으로 비교·추천 | `diagram compare` | 기준 행이 카드 사이에서 정렬되고 추천안을 강조 |
| 상하 관계·조직 구성 (3단계까지) | `diagram tree` | 연결선으로 소속과 범위를 표현 |
| 단계마다 줄어드는 전환·선별 | `diagram funnel` | 폭이 줄어드는 띠로 감소를 직관적으로 전달 |
| 기초에서 정점으로 쌓이는 수준 | `diagram pyramid` | 넓은 기반·좁은 정점으로 위계를 표현 |
| 2~3개 영역의 공통 부분 | `diagram venn` | 겹친 원으로 교집합 역할을 강조 |
| 항목별 금액·수치 크기 비교, 증감(음수 포함), 증감의 성분 분해 | `diagram bar` | 같은 축의 막대 길이와 끝의 값으로 크기를 바로 비교. 음수면 양방향, `series:`로 성분 누적 |
| 수집에서 최종 집계까지 무엇이 빠졌나 | `diagram flow` | 출처별 띠의 굵기로 건수를 보여 주고, 단계 합계가 안 맞으면 렌더를 멈춤 |
| 한 집단의 크기와 구성 | `diagram dotgrid` | 점 하나가 한 건. `shape: ring`이면 고리 모양 |
| 전체를 100%로 본 구성비 | `diagram share` | 막대 하나에 건수와 비율 |
| 출처·집단 사이의 겹침(venn으로 부족할 때) | `diagram upset` | 조합별 건수를 막대와 점으로 표시 |
| 항목마다 두세 시점의 비중·비율 변화 | `diagram dot` | 시작 빈 원에서 끝 점까지의 거리로 이동 방향과 크기를 보여 줌 |

수치 차트는 matplotlib 등 외부 이미지 대신 `diagram bar`·`diagram dot`을 먼저 씁니다. 테마 색·글꼴이 본문과 같아집니다. 레이더·선형 추이·트리맵처럼 네이티브 블록이 없는 차트만 이미지(`![설명](chart.svg)`)로 넣습니다.

---

## 2. 변형별 실전 레시피

### A. `steps` 레시피

#### A-1. 4단계 로드맵 (주차·페이즈 전개)
```markdown
```diagram steps
eyebrow: ROADMAP · 4단계 도입 일정
- PHASE 01 | 기반 정비 | 표준 스키마 정의 | 1~2주차
- PHASE 02 | 파일럿 연결 | 핵심 병목 1개 자동화 | 3~4주차 *
- PHASE 03 | 검증 및 보완 | 예외 케이스·게이트 점검 | 5~6주차
- PHASE 04 | 팀 확산 | 공용 템플릿 등록 | 7~8주차
```
```

#### A-2. 선행 → 후행 → 조건 목록 + 공통 기반 (`foundation`)
```markdown
```diagram steps
eyebrow: HANDOFF · 설계에서 자산 조건까지
- 01 · UPSTREAM | 목적·형식 정의 | 누가·언제 쓰는지 먼저 고정 *
- 02 · DOWNSTREAM | 출력 → 다음 입력 | 연결 없는 국소 자동화 지양
- 03 · ASSET | 4가지 조건 | items: 1. 검색 가능 ; 2. 타 산출물 연결 ; 3. 최신성 유지 ; 4. 생성 이력 추적
foundation: 최소 공통 레이어 | 1) 표준 저장 경로  +  2) 공용 검증 스크립트
```
```

#### A-3. 화살표 없는 병렬 옵션 비교 (`connect: false`)
```markdown
```diagram steps
eyebrow: OPTIONS · 3가지 운영 모델 비교
connect: false
- OPTION A | 중앙 집중형 | 전담팀이 모든 규칙을 직접 관리 | 일관성 높음 · 속도 느림
- OPTION B | 최소 표준 + 자율 | 입출력 규약만 맞추고 실행은 자율 * | 균형형 · 권장 모델
- OPTION C | 완전 분산형 ~muted | 팀별 개별 도구와 포맷 사용 | 초기 빠름 · 연결 불가
```
```

---

### B. `boundary` 레시피

#### B-1. 코어 시스템 vs 외부 어댑터 vs 출력 검수
```markdown
```diagram boundary
eyebrow: SYSTEM BOUNDARY · 코어 엔진과 외부 어댑터 분리
[코어 엔진 (변경 최소화) *]
- 스키마 검증기 | 필수 필드·대비비·한도 체크
- 벡터 렌더러 | PDF·PNG 출력 생성
[외부 입력 (프로젝트별 가변) ~muted]
- 테마(.ttl) | 브랜드 컬러·폰트 패밀리
- 원문(.md) | 도메인 문서·다이어그램 DSL
[출력 산출물 ~divided]
- A4 문서 | 계층형 Heading 기반 보고서
- 16:9 슬라이드 | 헤드라인 중심 발표 덱 + PNG
```
```

#### B-2. 자동화 영역 vs 사람 개입(HITL) 경계
```markdown
```diagram boundary
eyebrow: HITL BOUNDARY · AI 초안 생성과 사람 최종 승인 경계
[자동화 영역 (Agent)]
- 자료 수집·요약 | 원문 추출 및 구조화
- 초안 생성 | 표준 템플릿 기반 초안 작성
[사람 개입 게이트 (HITL) *]
- 수치·출처 대조 | 원문 링크와 수치 직접 확인
- 최종 승인·배포 | 대외 발송 및 의사결정 확정
```
```

---

### C. `pipeline` 레시피

#### C-1. 6단계 데이터/문서 검증 파이프라인 (승인 게이트 강조)
```markdown
```diagram pipeline
eyebrow: 6-STAGE PIPELINE · 단계별 입출력 및 검증 게이트
- 01 Ingest | ingest | raw.md
- 02 Parse | parse | ast.json
- 03 Check | validate | lint.log
- 04 Gate | review [HITL] | 승인·반려 *
- 05 Build | render | draft.pdf
- 06 Publish | release | dist/
```
```

#### C-2. 4단계 CI/CD 배포 파이프라인 (커스텀 슬롯 라벨)
```markdown
```diagram pipeline
eyebrow: RELEASE PIPELINE · 테스트 채널에서 정본 승격까지
- 01 Test | repository-test | 검증: | PNG 시각 검수
- 02 Audit | sensitive-scan | 검증: | 민감정보 0건
- 03 Promote | repository * | 산출: | v0.3.0 태그
- 04 Sync | submodule-bump | 대상: | 상위 레포 포인터
```
```

---

### D. `layers` 레시피

#### D-1. 하향식(Downstream) 4계층 플랫폼 아키텍처
```markdown
```diagram layers
eyebrow: ARCHITECTURE · 4계층 플랫폼 구조
direction: down
- 01 · CLIENT | 접점 계층 | items: CLI ; 웹 에디터 ; API 게이트웨이
- 02 · DOMAIN | 비즈니스 로직 * | 요청 검증 · 워크플로우 조율 · 권한 체크
- 03 · DATA | 저장 및 캐시 | items: 주 데이터베이스 ; 벡터 인덱스 ; 객체 스토리지
- 04 · INFRA | 기반 인프라 ~muted | 컨테이너 오케스트레이션 · 로그 수집
```
```

#### D-2. 상향식(Upstream) 역량 축적 모델 (`direction: up`)
```markdown
```diagram layers
eyebrow: CAPABILITY STACK · 기초 데이터에서 의사결정까지
direction: up
- 03 · DECISION | 경영·운영 의사결정 * | 지표 기반 우선순위 조정
- 02 · INSIGHT | 패턴 및 리스크 분석 | items: 이상 탐지 ; 추세 요약 ; 병목 진단
- 01 · RAW DATA | 원천 로그 및 문서 ~muted | 정형·비정형 데이터 수집
```
```

---

### E. `cycle` 레시피

#### E-1. 4노드 조직 학습 플라이휠
```markdown
```diagram cycle
eyebrow: LEARNING FLYWHEEL · 개인 실험의 조직 자산화 순환
center: 지속 자산화
- 01 | 자율 실험 | 현장 문제에 맞춘 빠른 프로토타이핑
- 02 | 방법 공유 | 결과물이 아닌 재현 가능한 절차를 기록 *
- 03 | 표준 승격 | 반복 검증된 패턴을 팀 공용 스킬로 승격
- 04 | 성과 인정 | 공유·기여 이력을 공식 평가와 연결
```
```

#### E-2. 3노드 PDCA / 품질 개선 루프
```markdown
```diagram cycle
eyebrow: QUALITY LOOP · 3단계 반복 개선 사이클
center: 품질 수렴
- 01 | 초안 작성 | Markdown 원문 및 다이어그램 구성
- 02 | 시각 검수 | PNG 변환 후 여백·정렬·가독성 점검 *
- 03 | 규약 반영 | 반복 수정 사항을 테마·가이드에 반영
```
```

---

### F. `timeline` 레시피

#### F-1. 분기별 출시 마일스톤
```markdown
```diagram timeline
eyebrow: MILESTONES · 가상 출시 일정
- 2099 Q1 | 문제 정의 | 인터뷰로 범위 확정
- 2099 Q2 | 시제품 | 핵심 흐름 내부 시험
- 2099 Q3 | 공개 베타 | 가상 고객 배포 *
- 2099 Q4 | 정식 출시 | 요금제 공개
```
```

### G. `gantt` 레시피

#### G-1. 6주 프로젝트 일정 (임계 작업 강조)
```markdown
```diagram gantt
eyebrow: SCHEDULE · 가상 6주 계획
columns: 1주 | 2주 | 3주 | 4주 | 5주 | 6주
- 요구사항 정리 | 1-2
- 화면 설계 | 2-3
- 핵심 기능 개발 | 3-5 *
- 품질 점검 | 5-6
```
```

### H. `quadrant` 레시피

#### H-1. 영향도 × 노력 우선순위 맵
```markdown
```diagram quadrant
eyebrow: PRIORITY MAP · 가상 과제 분류
x: 노력 낮음 | 노력 높음
y: 영향 낮음 | 영향 높음
quadrants: 바로 실행 | 계획 수립 | 틈새 처리 | 보류
- 검색 속도 개선 | tl *
- 결제 흐름 재설계 | tr
- 아이콘 정비 | bl
- 다국어 지원 | br
```
```

### I. `compare` 레시피

#### I-1. 3개 구성안 비교와 추천안 표시
```markdown
```diagram compare
eyebrow: OPTIONS · 가상 저장소 구성안
criteria: 초기 비용 | 운영 부담 | 확장성 | 전환 위험
- A안 · 단일 서버 | 가장 낮음 | 수동 백업 | 제한적 | 낮음
- B안 · 관리형 | 중간 | 자동 백업 | 높음 | 중간 *
- C안 · 분산 | 높음 | 전담 인력 | 매우 높음 | 높음
```
```

### J. `tree` 레시피

#### J-1. 3단계 조직도
```markdown
```diagram tree
eyebrow: ORG CHART · 가상 조직 구조
- 가상 사업부 | 방향과 예산
  - 제품팀 | 기획과 디자인
    - 기획 파트
    - 디자인 파트
  - 개발팀 | 서비스 구현 *
    - 서버 파트
  - 운영팀 | 고객 지원
```
```

### K. `funnel` 레시피

#### K-1. 가입 전환 퍼널 (값 + 설명)
```markdown
```diagram funnel
eyebrow: CONVERSION · 가상 가입 퍼널
- 방문 | 10,000 | 광고와 검색 유입
- 관심 | 3,200 | 요금 페이지 이동
- 가입 | 900 | 무료 체험 생성 *
- 결제 | 210 | 유료 전환
```
```

### L. `pyramid` 레시피

#### L-1. 역량 단계 (정점부터 나열)
```markdown
```diagram pyramid
eyebrow: CAPABILITY · 가상 역량 단계
- 전문화 | 새 방법을 설계
- 응용 | 팀 과제에 적용 *
- 이해 | 개념을 설명할 수 있음
- 기초 | 공통 용어를 익힘
```
```

### M. `venn` 레시피

#### M-1. 세 역량의 교집합 역할
```markdown
```diagram venn
eyebrow: OVERLAP · 가상 역할 정의
center: 제품 리더
- 사용자 이해 | 문제를 찾음
- 기술 이해 | 구현 비용을 판단 *
- 사업 이해 | 우선순위를 판단
```
```
