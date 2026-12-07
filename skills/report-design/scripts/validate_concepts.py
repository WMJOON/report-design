#!/usr/bin/env python3
"""Check a visualization concepts TTL against assets/ontology/viz-shapes.ttl (SHACL Core, pyshacl).

    python3 scripts/validate_concepts.py my-concepts.ttl [more.ttl ...]

Exit 0 when every file conforms, 1 with one line per violation otherwise. The render itself also stops with a
path such as `my-concepts.ttl#Customer: ...` on a bad concept, so this is the pre-flight/CI check.
Needs `pyshacl` (not required for rendering).
"""
import sys
from pathlib import Path

ONT = Path(__file__).resolve().parent.parent / "assets" / "ontology"


def main(argv):
    if not argv:
        sys.exit(__doc__)
    try:
        from pyshacl import validate
        from rdflib import Graph
        from rdflib.namespace import SH
    except ImportError:
        sys.exit("validate_concepts.py needs pyshacl (pip install pyshacl)")
    shapes = Graph().parse(str(ONT / "viz-shapes.ttl"), format="turtle")
    bad = 0
    for name in argv:
        data = Graph().parse(str(ONT / "viz-vocabulary.ttl"), format="turtle")
        data.parse(name, format="turtle")
        conforms, results, _ = validate(data, shacl_graph=shapes, inference="none")
        if conforms:
            print(f"OK   {name}")
            continue
        bad += 1
        for r in results.subjects(SH.resultSeverity, None):
            focus = results.value(r, SH.focusNode)
            path = results.value(r, SH.resultPath)
            msg = results.value(r, SH.resultMessage)
            print(f"FAIL {name}: {focus} {path if path else ''}: {msg}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
