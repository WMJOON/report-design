"""Fill-height fixtures (virtual data). gen.py OUT_DIR -> fill.md (fill=height) and off.md (same deck without it)."""
import sys
from pathlib import Path
OUT = Path(sys.argv[1])
A1 = """eyebrow: ARCH · 가상 한 줄 흐름
- 접수 | 문의 수신 | 1,1
- 분류 | 유형 판별 | 2,1 *
- 처리 | 요청 반영 | 3,1
- 알림 | 결과 안내 | 4,1
- 접수 > 분류
- 분류 > 처리
- 처리 > 알림"""
A5 = """eyebrow: ARCH · 가상 다섯 단계
- 수집 | 가상 원천 | 1,1
- 정제 | 형식 통일 | 2,1
- 검증 | 규칙 점검 | 3,1 *
- 적재 | 저장소 | 4,1
- 공유 | 보고 | 5,1
- 수집 > 정제
- 정제 > 검증
- 검증 > 적재
- 적재 > 공유"""
A3T = """eyebrow: ARCH · 가상 세 노드
- 요청 | 1,1
- 판단 | 2,1 *
- 응답 | 3,1
- 요청 > 판단
- 판단 > 응답"""
A2R = """eyebrow: ARCH · 가상 두 줄
- 접수 | 문의 수신 | 1,1
- 분류 | 유형 판별 | 2,1
- 처리 | 요청 반영 | 1,2 *
- 알림 | 결과 안내 | 2,2
- 접수 > 분류
- 분류 > 처리
- 처리 > 알림"""
SCH = """eyebrow: SCHEMA · 가상 주문 구조
- table 고객 | public | 1,1
  - id | PK | uuid
  - email | UQ | text
- table 주문 | public | 2,1 *
  - id | PK | uuid
  - customer_id | FK | uuid
- table 품목 | public | 2,2
  - order_id | FK | uuid
  - qty | NN | integer
- 주문 > 고객 | 고객 참조
- 품목 > 주문 | 주문 참조"""
TREE = """eyebrow: TREE · 가상 조직
- 가상 본부 | 전체 조율
  - 기획팀 | 방향 설정
    - 전략 파트
    - 분석 파트
  - 운영팀 | 일상 운영
    - 지원 파트
  - 개발팀 | 기능 구현
    - 서버 파트
    - 화면 파트"""
PROC = """eyebrow: PROCESS · 가상 처리
lanes: CUS=고객 | OPS=운영팀
steps: 요청 | 정리 | 출시
- CUS | 1 | 요청 접수 | 가상 요청
- OPS | 2 | 요구 정리 | 명세 작성
- OPS | 3 | 출시 | 배포
- CUS,1 > OPS,2
- OPS,2 > OPS,3"""
MAT = """eyebrow: MATRIX · 가상 대응표
cols: 접수 | 처리 | 완료
values: OK=바로 처리 @green | CHK=확인 후 처리 @amber
row: R1 | 조회 | demo.view
row: R2 | 변경 | demo.edit
row: R3 | 취소 | demo.void
- R1 | 1 | OK | A-1
- R2 | 2 | CHK | A-2
- R3 | 3 | OK | A-3"""


def fence(v, body, opt):
    return f"```diagram {v}{(' ' + opt) if opt else ''}\n{body}\n```\n"


def cell(fig):
    return "````columns 2\n- 왼쪽 칸은 설명입니다\n- 가상 데이터만 씁니다\n|||\n" + fig + "````\n"


def deck(f, g=""):
    sl = [
        ("1행 architecture · 전체 폭", fence("architecture", A1, f)),
        ("1행 architecture 5노드 · 칸", cell(fence("architecture", A5, f))),
        ("1행 architecture 부제 없음 · 칸", cell(fence("architecture", A3T, f))),
        ("2행 architecture · 칸", cell(fence("architecture", A2R, f))),
        ("group 1 · 1행", cell(fence("architecture", A1, (f + " group=g1").strip()))),
        ("group 2 · 2행", cell(fence("architecture", A2R, (f + " group=g1").strip()))),
        ("schema · 칸", cell(fence("schema", SCH, f))),
        ("tree · 전체 폭", fence("tree", TREE, f)),
        ("tree · 칸", cell(fence("tree", TREE, f))),
        ("process · 전체 폭", fence("process", PROC, f)),
        ("process · 칸", cell(fence("process", PROC, f))),
        ("matrix · 칸", cell(fence("matrix", MAT, f))),
        ("matrix · 전체 폭", fence("matrix", MAT, f)),
    ]
    return "---\ntitle: 가상 세로 채움 fixture\n---\n\n" + "\n\n".join(f"---\n\n## {t}\n\n{b}" for t, b in sl)


(OUT / "fill.md").write_text(deck("fill=height"), encoding="utf-8")
(OUT / "off.md").write_text(deck(""), encoding="utf-8")
