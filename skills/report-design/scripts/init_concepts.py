#!/usr/bin/env python3
"""Create a project concepts TTL from the built-in visualization concepts.

    init_concepts.py my-concepts.ttl --from Customer,AiAgent      # pick some
    init_concepts.py my-concepts.ttl --all                        # all built-in concepts

Never overwrites: an existing output file stops the command. The file ends with a commented example for
adding your own concept. Reference concepts in Markdown as `~Customer` after pointing the document at the
file (frontmatter `concepts: ./my-concepts.ttl`, or `render_md.py --concepts my-concepts.ttl`).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ttl_loader import BUILTIN_CONCEPTS, VIZ_NAMES, read_concept_file  # noqa: E402

HEADER = '''@prefix pc: <https://example.org/ontology/project-concept#> .
@prefix rd: <https://example.org/ontology/report-design#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .

# Project visualization concepts (started from report-design's built-in set).
# A concept gives a name a label and a palette colour. In Markdown write `~Name` on a diagram node;
# this file is searched before the built-in concepts, so a name defined here overrides the built-in one.
# rd:semanticColor must be one of: {palette}.
# Optional print-safe cues besides colour: rd:dashPattern "3,2" and rd:stripes 2 (1-4); rd:chipLabel "CUS" (1-4 characters) for `kind-style: chip`.
# Check this file with: python3 scripts/validate_concepts.py <this file>

'''

FOOTER = '''
# --- add your own concept (uncomment and edit) ---------------------------------------------
# pc:Escalation a skos:Concept ;
#     skos:prefLabel "에스컬레이션"@ko , "Escalation"@en ;
#     rd:semanticColor rd:vizOrange ;
#     rd:dashPattern "3,2" ;
#     rd:stripes 2 .
'''


def main():
    ap = argparse.ArgumentParser(description="Create a project concepts TTL from the built-in concepts.")
    ap.add_argument("output", type=Path, help="TTL file to create (must not exist)")
    ap.add_argument("--from", dest="names", default="", help="comma-separated built-in concept names, e.g. Customer,AiAgent")
    ap.add_argument("--all", action="store_true", help="include every built-in concept")
    a = ap.parse_args()
    builtin = read_concept_file(BUILTIN_CONCEPTS)
    if a.all:
        names = list(builtin)
    else:
        names = [n.strip() for n in a.names.split(",") if n.strip()]
    if not names:
        sys.exit(f"nothing to write: pass --from {','.join(list(builtin)[:2])} or --all (built-in: {', '.join(builtin)})")
    unknown = [n for n in names if n not in builtin]
    if unknown:
        sys.exit(f"unknown built-in concept(s): {', '.join(unknown)} (built-in: {', '.join(builtin)})")
    if a.output.exists():
        sys.exit(f"{a.output} already exists; not overwriting (choose another name or remove it first)")
    parts = [HEADER.format(palette=", ".join(VIZ_NAMES))]
    for n in dict.fromkeys(names):
        c = builtin[n]
        labels = f'"{c["label"]}"@ko'
        if c["label_en"]:
            labels += f' , "{c["label_en"]}"@en'
        parts.append(f"pc:{n} a skos:Concept ;\n    skos:prefLabel {labels} ;\n    rd:semanticColor rd:viz{c['color'].capitalize()} .\n")
    parts.append(FOOTER)
    a.output.write_text("\n".join(parts), encoding="utf-8")
    print(f"wrote {a.output} ({len(dict.fromkeys(names))} concepts)")


if __name__ == "__main__":
    main()
