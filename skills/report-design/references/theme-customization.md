# Theme Customization Guide (`assets/theme/*.ttl`)

`report-design`은 **레이아웃·타이포그래피(`assets/layout/*.ttl`)** 와 **폰트·컬러 테마(`assets/theme/*.ttl`)** 를 엄격히 분리합니다. 새 브랜드나 프로젝트용 테마를 만들 때는 `assets/theme/` 아래에 `.ttl` 파일 하나만 추가하면 됩니다.

## 1. 테마가 지켜야 할 제약 (`ttl_loader.py` 검증)

1. **타이포그래피·레이아웃 선언 금지**: 테마 파일 안에 `rd:hasTypography`, `rd:TypographyRole`, `rd:Layout`을 넣으면 로더가 즉시 에러를 반환합니다.
2. **필수 컬러 토큰 16개 (`#RRGGBB` 6자리 Hex)**:
   - 문서용 8개: `primaryColor`, `accentColor`, `textColor`, `mutedColor`, `surfaceColor`, `surfaceAccentColor`, `borderColor`, `whiteColor`
   - 다이어그램용 8개: `diagramPaper`, `diagramPaper2`, `diagramInk`, `diagramMuted`, `diagramSoft`, `diagramRule`, `diagramAccent`, `diagramAccentTint`
3. **WCAG 2.x 대비비 자동 검증**:
   - `whiteColor` 배경 대비: `primaryColor >= 4.5:1`, `accentColor >= 4.5:1`, `textColor >= 7.0:1`
   - `diagramPaper` 배경 대비: `diagramInk >= 7.0:1`, `diagramAccent >= 4.5:1`, `diagramMuted >= 4.5:1`, `diagramSoft >= 4.5:1`
4. **시각화 전용 범주형 팔레트(선택, 문서·다이어그램 색과 별개 토큰)**: `rd:viz<이름><Face|Line|Band>` 24개 — 이름은 rose·orange·amber·green·teal·blue·violet·magenta, 면(Face)=옅은 채움, 선(Line)=테두리·글자, 띠(Band)=줄무늬. 일부 이름만 정의하면 그 이름은 세 단계를 모두 가져야 하고, 정의하지 않으면 해당 테마에서는 `@이름`·개념 색을 쓸 수 없습니다(오류). 자동 검증: `Face` 위 `diagramMuted >= 4.5:1`, `Line`의 `Face` 대비 `>= 4.5:1`. 권장 설계: 8색이 같은 명도·채도(OKLCH 면 L≈.945 C≈.03, 선 L≈.46 C≈.115, 띠 L≈.60 C≈.125)에 색상각만 약 45° 간격으로 분산하고, 따뜻한 테마는 따뜻한 쪽, 차가운 테마는 차가운 쪽으로 약 10% 기울입니다. 개념이 이 이름을 가리키는 방법은 `diagram-grammar.md`의 "Colour by meaning"을 보세요. 기존 bar·dot·line 차트 색은 이 팔레트를 쓰지 않습니다.

---

## 2. 바로 복사해 쓰는 커스텀 테마 프리셋

### 프리셋 A: Forest & Amber (리서치·지속가능성 보고서용)
```turtle
@prefix rd: <https://example.org/ontology/report-design#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

rd:ForestTheme a rd:Theme ;
    rdfs:label "Forest & Amber Theme"@en , "포레스트·앰버 테마"@ko ;
    rd:fontFamily "Noto Sans KR" ;
    rd:defaultFooterRight "" ;

    rd:primaryColor "#1B4332" ;
    rd:accentColor "#B45309" ;
    rd:textColor "#1F2933" ;
    rd:mutedColor "#52606D" ;
    rd:surfaceColor "#F4F7F5" ;
    rd:surfaceAccentColor "#FEF3C7" ;
    rd:borderColor "#D1DDD6" ;
    rd:whiteColor "#FFFFFF" ;

    rd:diagramPaper "#F5F7F5" ;
    rd:diagramPaper2 "#E8EEE9" ;
    rd:diagramInk "#1F2933" ;
    rd:diagramMuted "#4A5D52" ;
    rd:diagramSoft "#52606D" ;
    rd:diagramRule "#BCC9C0" ;
    rd:diagramAccent "#B45309" ;
    rd:diagramAccentTint "#FEF3C7" .
```

### 프리셋 B: Monochrome Ink & Crimson (기술 RFC·아키텍처 리뷰용)
```turtle
@prefix rd: <https://example.org/ontology/report-design#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

rd:MonoCrimsonTheme a rd:Theme ;
    rdfs:label "Monochrome & Crimson Theme"@en , "모노크롬·크림슨 테마"@ko ;
    rd:fontFamily "Noto Sans KR" ;
    rd:defaultFooterRight "Technical RFC" ;

    rd:primaryColor "#18181B" ;
    rd:accentColor "#B91C1C" ;
    rd:textColor "#18181B" ;
    rd:mutedColor "#52525B" ;
    rd:surfaceColor "#F4F4F5" ;
    rd:surfaceAccentColor "#FEF2F2" ;
    rd:borderColor "#D4D4D8" ;
    rd:whiteColor "#FFFFFF" ;

    rd:diagramPaper "#F4F4F5" ;
    rd:diagramPaper2 "#E4E4E7" ;
    rd:diagramInk "#18181B" ;
    rd:diagramMuted "#52525B" ;
    rd:diagramSoft "#52525B" ;
    rd:diagramRule "#A1A1AA" ;
    rd:diagramAccent "#B91C1C" ;
    rd:diagramAccentTint "#FEF2F2" .
```

## 3. 커스텀 테마 적용 실행

```bash
uv run --with reportlab --with pypdf --with rdflib python3 scripts/render_md.py \
  --input /path/to/doc.md \
  --layout document \
  --theme /path/to/my-brand.ttl \
  --output /path/to/output.pdf
```

## 폰트 추가와 칩 글자 세로 중심

`rd:fontFamily`는 `scripts/ttl_loader.py`의 `FONT_PROFILES`(regular/semibold/bold 파일 이름)에 있는 폰트만 쓸 수 있다. 폰트를 추가하려면 거기에 프로필 한 줄을 넣고 TrueType(glyf) 파일을 `--font-dir`에 둔다. 다이어그램 칩 안 글자의 세로 중심은 상수가 아니라 **폰트 파일에서 직접 읽은 글자 몸 범위**(`scripts/font_metrics.py`: 대문자·숫자와 한글 대표 글리프의 yMin/yMax, 추가 의존성 없음)로 계산하므로 새 폰트도 자동 보정된다. 확인: `python3 -c "import sys; sys.path.insert(0,'scripts'); import font_metrics as f; print(f.text_mid_em('/path/Font-Bold.ttf','CUS'))"`로 값을 보고(Noto Sans KR ≈ 0.395em), 샘플을 300dpi로 렌더해 칩 위·아래 여백 차가 ±1px인지 본다(`tests/test_text_metrics.py`의 측정 방식). 파일을 읽을 수 없거나 샘플 글리프가 없으면 기본값 0.395em으로 돌아가며 경고가 한 번 출력된다.
