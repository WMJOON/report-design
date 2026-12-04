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
