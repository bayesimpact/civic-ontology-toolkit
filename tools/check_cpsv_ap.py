"""Check an RDF export against the official SHACL shapes of CPSV-AP 3.2.0.

    uv run civic rdf <folder> <out>
    uv run --no-project --with pyshacl==0.40.2 python tools/check_cpsv_ap.py <out>

Prints whether the graph conforms, what is missing, and how many nodes each shape really looked at: a shape without a node
proves nothing, and a graph without any public service never counts as conforming. Then it breaks the graph on purpose, one mandatory or typed field at a time, and each break must be caught.
Exit 0 when it conforms and every break is caught, 1 otherwise. The shapes are downloaded once and compared with a fixed
fingerprint. They are never changed here.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

from pyshacl import validate
from rdflib import RDF, Graph, Literal, Namespace, URIRef

SHAPES = "https://semiceu.github.io/CPSV-AP/releases/3.2.0/shacl/cpsv-ap-SHACL.ttl"
SHA256 = "a314fa6bf8e1b613af7ed75fb9f4423d30a16b6fb93b4d3f05168f697bc37b30"
SH = Namespace("http://www.w3.org/ns/shacl#")


def official(path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(SHAPES, timeout=60) as r:
            path.write_bytes(r.read())
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise SystemExit(f"{path} is not the official file of release 3.2.0")
    shapes = Graph().parse(path, format="turtle")
    for prefix, space in (("cv", "http://data.europa.eu/m8g/"), ("cpsv", "http://purl.org/vocab/cpsv#"), ("dct", "http://purl.org/dc/terms/"), ("eli", "http://data.europa.eu/eli/ontology#"), ("locn", "http://www.w3.org/ns/locn#")):
        shapes.bind(prefix, space, override=True, replace=True)
    return shapes


def problems(graph, shapes):
    """One line per failure: the class, the property, the rule, the node."""
    conforms, results, _ = validate(graph, shacl_graph=shapes, inference="none", advanced=False)
    name = lambda x: x.n3(shapes.namespace_manager) if x is not None else ""
    owner = {p: s for s, p in shapes.subject_objects(SH.property)}
    found = []
    for r in results.subjects(RDF.type, SH.ValidationResult):
        shape = results.value(r, SH.sourceShape)
        found.append((name(shapes.value(owner.get(shape, shape), SH.targetClass)), name(results.value(r, SH.resultPath)),
                      name(results.value(r, SH.sourceConstraintComponent)).split("#")[-1].strip(">").removesuffix("ConstraintComponent").removeprefix("sh:").removeprefix("shacl:"), str(results.value(r, SH.focusNode))))
    return conforms, sorted(found)


def targets(graph, shapes):
    return {s: set(graph.subjects(RDF.type, shapes.value(s, SH.targetClass))) for s in shapes.subjects(RDF.type, SH.NodeShape)}


def breaks(graph, shapes, looked, failing):
    """For each field a shape controls and the graph holds correctly: remove it when it is mandatory, or put a wrong value there."""
    for shape, nodes in sorted(looked.items()):
        for p in sorted(shapes.objects(shape, SH.property), key=str):
            path = shapes.value(p, SH.path)
            node = next((n for n in sorted(nodes) if (n, path, None) in graph and (path.n3(shapes.namespace_manager), str(n)) not in failing), None)
            if node is None:
                continue
            held = list(graph.objects(node, path))
            if shapes.value(p, SH.minCount) is not None:
                yield shape, path, "missing", node, held, []
            if shapes.value(p, SH["class"]) is not None or shapes.value(p, SH.datatype) is not None:
                yield shape, path, "wrong value", node, held, [Literal(7)]
            if shapes.value(p, SH.maxCount) is not None:
                yield shape, path, "twice", node, [], [Literal("again")]


def caught(graph, shapes, change):
    """Only the node that changes is checked again, with everything it points to."""
    shape, path, kind, node, out, new = change
    small = Graph()
    for t in graph.triples((node, None, None)):
        small.add(t)
        for kept in graph.triples((t[2], RDF.type, None)) if not isinstance(t[2], Literal) else ():
            small.add(kept)
    count = lambda g: Counter(x[:3] for x in problems(g, shapes)[1] if x[3] == str(node))
    before = count(small)
    for o in out:
        small.remove((node, path, o))
    for o in new:
        small.add((node, path, o))
    after, field = count(small), path.n3(shapes.namespace_manager)
    return any(n > before[k] for k, n in after.items() if k[1] == field)


def check(out, shapes_path, controls=True):
    shapes = official(shapes_path)
    graph = Graph().parse(out / "civic.ttl", format="turtle")
    data = json.loads((out / "civic.jsonld").read_text("utf-8"))
    # Civic emits only an inline prefix dictionary. Never resolve a supplied remote context.
    context = data.pop("@context", None)
    if (not isinstance(context, dict) or any(k.startswith("@") or not isinstance(v, str) for k, v in context.items())
            or '"@context":' in json.dumps(data)):
        raise ValueError("Expected one inline Civic JSON-LD context")
    twin = Graph().parse(data=json.dumps({"@context": context, **data}), format="json-ld")
    conforms, found = problems(graph, shapes)
    services = sorted(str(s) for s in graph.subjects(RDF.type, URIRef("http://purl.org/vocab/cpsv#PublicService")))
    issues = {s: [] for s in services}
    for _, field, rule, node in found:
        if node in issues:
            issues[node].append({"field": field, "rule": rule})
    empty = not services
    same = set(graph) == set(twin)
    looked, name = targets(graph, shapes), lambda x: x.n3(shapes.namespace_manager)
    tried = [(name(shapes.value(c[0], SH.targetClass)), name(c[1]), c[2], caught(graph, shapes, c)) for c in breaks(graph, shapes, looked, {(x[1], x[3]) for x in found})] if controls else []
    return {
        "triples": len(graph), "same_graph": same, "empty": empty, "conforms": same and conforms and not empty,
        "service_issues": issues, "services": len(services),
        "services_with_direct_errors": sum(bool(v) for v in issues.values()),
        "looked_at": {name(shapes.value(s, SH.targetClass)): len(n) for s, n in sorted(looked.items()) if n},
        "never_tested": sorted({name(shapes.value(s, SH.targetClass)) for s, n in looked.items() if not n}),
        "problems": [{"class": c, "field": p, "rule": r, "nodes": n} for (c, p, r), n in Counter(x[:3] for x in found).most_common()],
        "nodes": found, "breaks": len(tried), "missed": [t[:3] for t in tried if not t[3]],
    }


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("out", type=Path, help="folder written by civic rdf")
    a.add_argument("--shapes", type=Path, default=Path.home() / ".cache/civic/cpsv-ap-3.2.0-SHACL.ttl")
    a.add_argument("--no-breaks", action="store_true", help="skip the graphs broken on purpose")
    a.add_argument("--json", type=Path, help="also write the full result here")
    o = a.parse_args()
    r = check(o.out, o.shapes, not o.no_breaks)
    print(f"{r['triples']} triples. Turtle and JSON-LD {'hold the same graph' if r['same_graph'] else 'DIFFER'}.")
    print(f"{r['services_with_direct_errors']} of {r['services']} services with direct violations. Linked resources are checked separately.")
    print(f"CPSV-AP 3.2.0: {'conforms' if r['conforms'] else 'NOTHING TO CHECK, the graph holds no public service' if r['empty'] else 'DOES NOT CONFORM'}\n\nNodes looked at, by class")
    print("\n".join(f"{n:7} {c}" for c, n in r["looked_at"].items()))
    print(f"Never tested here: {', '.join(r['never_tested'])}")
    if r["problems"]:
        print("\nProblems\n" + "\n".join(f"{x['nodes']:7} {x['class']} {x['field']} {x['rule']}" for x in r["problems"]))
    print(f"\n{r['breaks']} graphs broken on purpose, {len(r['missed'])} not caught" + "".join(f"\n        {' '.join(m)}" for m in r["missed"]))
    if o.json:
        o.json.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", "utf-8")
    sys.exit(0 if r["conforms"] and r["same_graph"] and not r["missed"] else 1)


if __name__ == "__main__":
    main()
