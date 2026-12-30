"""RDF: the same facts as `civic build`, in Turtle and JSON-LD. Standard library only, no network.

Each fact stays a node of its own, with its condition, its source and its dates. A folder can also hold cpsv-ap.json, which
says how its words meet the European vocabulary for public services. Nothing is made up to fill a mandatory field: what the
facts do not say is left out, and tools/check_cpsv_ap.py reports it.
"""
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from . import engine, markdown
from .build import applies, prepared
from .hold import base, slug

PREFIXES = {
    "adms": "http://www.w3.org/ns/adms#", "civic": "urn:civic-ontology:", "cpsv": "http://purl.org/vocab/cpsv#", "cv": "http://data.europa.eu/m8g/",
    "dcat": "http://www.w3.org/ns/dcat#", "dct": "http://purl.org/dc/terms/", "eli": "http://data.europa.eu/eli/ontology#", "foaf": "http://xmlns.com/foaf/0.1/",
    "locn": "http://www.w3.org/ns/locn#", "org": "http://www.w3.org/ns/org#", "prov": "http://www.w3.org/ns/prov#", "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#", "schema": "https://schema.org/", "skos": "http://www.w3.org/2004/02/skos/core#",
    "time": "http://www.w3.org/2006/time#", "xsd": "http://www.w3.org/2001/XMLSchema#",
}
TYPE = PREFIXES["rdf"] + "type"
IN_FORCE = {"current", "due", "undated", "archive", "dependency"}  # an ended, coming, missing or disputed fact is no answer for today


def full(name):
    """cpsv:Rule, written in full. A prefix nobody declared stops the export."""
    if not isinstance(name, str):
        raise ValueError("Expected a prefixed name in cpsv-ap.json")
    prefix, _, rest = name.partition(":")
    if prefix not in PREFIXES or not re.fullmatch(r"[A-Za-z][\w-]*", rest):
        raise ValueError(f"Unknown name in the mapping: {name}")
    return PREFIXES[prefix] + rest


def safe(iri):
    """The characters an IRI cannot hold, percent-encoded."""
    return re.sub(r"[\x00-\x20<>\"{}|\\^`]|%(?![0-9A-Fa-f]{2})", lambda m: "".join(f"%{b:02X}" for b in m[0].encode()), iri)


class Graph:
    """Triples without blank nodes, so that two exports of the same facts are the same file."""

    def __init__(self):
        self.triples = {}

    def add(self, s, p, o):
        if p.startswith(("http://", "https://", "urn:")):
            if safe(p) != p:
                raise ValueError("Invalid predicate IRI")
        else:
            p = full(p)
        self.triples[(s, p, o)] = None

    def link(self, s, p, iri):
        if not re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:.+", iri):
            raise ValueError(f"Expected an absolute IRI: {iri}")
        self.add(s, p, ("iri", iri))

    def text(self, s, p, value, language=""):
        if value:
            self.add(s, p, ("text", value, language))

    def typed(self, s, p, value, kind):
        if value:
            self.add(s, p, ("typed", value, full(kind)))

    def subjects(self):
        """{subject: {predicate: [objects]}}, in a stable order, the type first."""
        out = {}
        for s, p, o in sorted(self.triples, key=lambda t: (t[0], t[1] != TYPE, t[1], t[2])):
            out.setdefault(s, {}).setdefault(p, []).append(o)
        return out


def short(iri):
    for prefix, space in PREFIXES.items():
        if iri.startswith(space) and re.fullmatch(r"[A-Za-z][\w-]*", iri[len(space):], re.A):
            return f"{prefix}:{iri[len(space):]}"
    return None


def quoted(text):
    named = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"}
    return '"' + re.sub(r'[\\"\x00-\x1f\x7f]', lambda m: named.get(m[0]) or f"\\u{ord(m[0]):04X}", text) + '"'


def turtle(graph):
    name = lambda iri: short(iri) or f"<{iri}>"

    def value(o):
        if o[0] == "iri":
            return name(o[1])
        return quoted(o[1]) + (f"@{o[2]}" if o[0] == "text" and o[2] else f"^^{name(o[2])}" if o[0] == "typed" else "")
    lines = [f"@prefix {k}: <{v}> ." for k, v in PREFIXES.items()]
    for s, rows in graph.subjects().items():
        body = " ;\n  ".join(f"{'a' if p == TYPE else name(p)} {', '.join(map(value, objects))}" for p, objects in rows.items())
        lines += ["", f"{name(s)} {body} ."]
    return "\n".join(lines) + "\n"


def jsonld(graph):
    def value(o):
        if o[0] == "iri":
            return {"@id": o[1]}
        return {"@value": o[1], **({"@type": o[2]} if o[0] == "typed" else {"@language": o[2]} if o[2] else {})}
    nodes = [{"@id": s, **{"@type" if p == TYPE else short(p) or p: [o[1] for o in objects] if p == TYPE else [value(o) for o in objects] for p, objects in rows.items()}}
             for s, rows in graph.subjects().items()]
    return json.dumps({"@context": PREFIXES, "@graph": nodes}, ensure_ascii=False, indent=1) + "\n"


def rules_of(mapping, term, kind):
    """The lines of the mapping that apply to this word, for a subject of this type."""
    return [r for r in mapping.get("terms", {}).get(term, []) if kind in r["on"]]


def checked_mapping(mapping, tables):
    """A mapping that names a word the ontology does not have would be silently useless."""
    if not isinstance(mapping, dict) or mapping.get("profile", "CPSV-AP 3.2.0") != "CPSV-AP 3.2.0":
        raise ValueError("Expected CPSV-AP 3.2.0 in cpsv-ap.json")
    types = {t["type"] for t in tables.get("types", [])}
    terms = {t["property"] for t in tables.get("properties", [])} | {t["relation"] for t in tables.get("relations", [])}
    rules, none = mapping.get("terms", {}), mapping.get("none", {})
    if not all(isinstance(obj, dict) for obj in (mapping.get("types", {}), rules, none)):
        raise ValueError("Expected objects for types, terms and none in cpsv-ap.json")
    if any(not isinstance(rows, list) or any(not isinstance(row, dict) or not isinstance(row.get("on"), list)
                                            for row in rows) for rows in rules.values()):
        raise ValueError("Expected lists of mapping rules with an on array")
    subjects = {kind for rows in rules.values() for row in rows for kind in row["on"]}
    mapped_types = set(mapping.get("types", {})) | set(none.get("types", {}))
    mapped_terms = set(rules) | set(none.get("terms", {}))
    unknown = ((mapped_types | subjects) - types) | (mapped_terms - terms)
    if unknown:
        raise ValueError(f"cpsv-ap.json names words that ONTOLOGY.md does not have: {', '.join(sorted(unknown))}")
    silent = ((types - mapped_types) | (terms - mapped_terms)) if mapping else set()
    if silent:
        raise ValueError(f"cpsv-ap.json says nothing about: {', '.join(sorted(silent))}. Give an equivalent, or a reason under \"none\"")
    for group in ("types", "terms"):
        excluded = none.get(group, {})
        if set(mapping.get(group, {})) & set(excluded) or not all(isinstance(x, str) and x.strip() for x in excluded.values()):
            raise ValueError(f"Conflicting or unexplained exclusions under none.{group}")
    for item in mapping.get("types", {}).values():
        full(item["class"])
        full(item["name"])
    for term, rows in rules.items():
        if not rows or not all(row["on"] for row in rows):
            raise ValueError(f"No mapping for {term}")
        for row in rows:
            full(row["property"])
            for key in ("class", "value", "label"):
                if key in row:
                    full(row[key])
            if (row.get("value") or row.get("inverse")) and not row.get("class"):
                raise ValueError(f"Missing target class for {term}")
    return mapping


def graph_of(folder, day=None, parents=(), drafts=False, start=None):
    """The published facts as a graph, and a few counts."""
    model, whole, report, notice = prepared(folder, day, parents, drafts)
    waiting = {f["id"] for f in whole["facts"] if f.get("draft")}
    tables = markdown.read(folder.path("ONTOLOGY.md").read_text("utf-8"))["tables"]
    mapping, declared = checked_mapping(folder.read("cpsv-ap.json", {}), tables), folder.read("sources.json", {})
    language, start = model.get("language", "en"), start or f"urn:civic:{model['scope']}:"
    uri = urlsplit(start)
    if not (uri.scheme == "urn" and uri.path or uri.scheme in ("https", "http") and uri.hostname) or "#" in start or "?" in start:
        raise ValueError("Use an absolute HTTP(S) or URN base without a query or fragment")
    if not start.endswith(("/", ":")):
        start += "/"
    if not re.fullmatch(r"[a-zA-Z]+(?:-[a-zA-Z0-9]+)*", language):
        raise ValueError("Invalid RDF language tag")
    french, g = language.startswith("fr"), Graph()
    root, node, word = safe(start + "ontology"), lambda id: safe(start + id), lambda kind, name: safe(f"{start}vocabulary/{kind}/{name}")
    personal = {k for k, t in model["types"].items() if t.get("personal")}

    # The catalogue
    about = mapping.get("catalogue", {})
    g.link(root, "rdf:type", full("dcat:Dataset"))
    g.text(root, "dct:title", model["name"], language)
    g.text(root, "dct:description", about.get("description"), language)
    g.text(root, "dct:identifier", model["scope"])
    g.text(root, "civic:notice", notice, language)
    g.typed(root, "civic:stateOn", report["day"], "xsd:date")
    if about.get("publisher"):
        publisher = safe(about["publisher"]["id"])
        g.link(root, "dct:publisher", publisher)
        g.link(publisher, "rdf:type", full("foaf:Agent"))
        g.text(publisher, "dct:title", about["publisher"]["name"], language)
        g.text(publisher, "dct:identifier", about["publisher"]["id"])

    # The vocabulary. A term used on two types is not used on things that are both, so rdfs:domain would be wrong here.
    for t in tables.get("types", []):
        if t["type"] in personal:
            continue
        me = word("type", t["type"])
        g.link(me, "rdf:type", full("rdfs:Class"))
        g.link(me, "rdfs:isDefinedBy", root)
        g.text(me, "rdfs:label", t.get("label") or t["type"].replace("_", " "), language)
        g.text(me, "skos:definition", t.get("meaning"), language)
        if t.get("parent") and t["parent"] not in personal:
            g.link(me, "rdfs:subClassOf", word("type", t["parent"]))
        if t["type"] in mapping.get("types", {}):
            g.link(me, "skos:closeMatch", full(mapping["types"][t["type"]]["class"]))
    for kind, rows in (("property", tables.get("properties", [])), ("relation", tables.get("relations", []))):
        for t in rows:
            me = word(kind, t[kind])
            g.link(me, "rdf:type", full("rdf:Property"))
            g.link(me, "rdfs:isDefinedBy", root)
            g.text(me, "rdfs:label", t.get("label") or t[kind].replace("_", " "), language)
            g.text(me, "skos:definition", t.get("meaning"), language)
            for column, side in (("on", "schema:domainIncludes"), ("to", "schema:rangeIncludes")):
                for x in markdown.split(t.get(column)):
                    if x not in personal:
                        g.link(me, side, word("type", x))

    # The things the facts are about
    kinds, classes = {e["id"]: e["type"] for e in report["entities"]}, {}
    for e in report["entities"]:
        me = node(e["id"])
        g.link(me, "rdf:type", word("type", e["type"]))
        g.link(me, "rdfs:isDefinedBy", root)
        g.text(me, "rdfs:label", e["name"], language)
        known = mapping.get("types", {}).get(e["type"])
        if known:
            classes[e["id"]] = known["class"]
            g.link(me, "rdf:type", full(known["class"]))
            g.text(me, "dct:identifier", f"{model['scope']}:{e['id']}")
            g.text(me, known["name"], e["name"], language)
            if known["class"] == "cpsv:PublicService":
                g.link(root, "dct:hasPart", me)

    def direct(subject, term, target):
        """A bare link says "always". It is only written when no condition was given."""
        g.link(node(subject), word("relation", term), node(target))
        for r in rules_of(mapping, term, kinds[subject]):
            if classes.get(target) == r["class"] and (subject in classes or r.get("inverse")):
                g.link(*((node(target), r["property"], node(subject)) if r.get("inverse") else (node(subject), r["property"], node(target))))

    # The facts
    known = {s["url"]: {k: s.get(k) or declared.get(k) for k in ("licence", "licence_url", "publisher")} for s in folder.sources.values()}
    updated = {c["url"]: c["updated_at"][:10] for c in folder.captures.values() if engine.is_day((c.get("updated_at") or "")[:10])}
    # A structural link can be backed by a draft, a restricted fact or an
    # expired condition even when BOTH endpoints are public. Only a link
    # without a corresponding fact can stand on its own.
    links = {(r["from"], r["word"], r["to"]) for r in report["relations"]}
    by_term = {}
    for a, w, to in sorted(links):
        by_term.setdefault((a, w), []).append(to)
    backed = {(f["entity"], base(f["name"])) for f in whole["facts"]}
    projected = 0
    relations = {t["relation"] for t in tables.get("relations", [])}
    for f in report["facts"]:
        if f.get("shared"):
            continue  # held by the level above, which exports it
        me, subject, term = node(f["id"]), f["entity"], base(f["name"])
        condition, when = f.get("condition"), applies(f, french)
        g.link(me, "rdf:type", full("civic:Fact"))
        g.link(me, "rdfs:isDefinedBy", root)
        g.link(me, "civic:subject", node(subject))
        g.link(me, "civic:term", word("relation" if term in relations else "property", term))
        g.text(me, "rdf:value", f["value"], language)
        g.text(me, "civic:condition", condition, language)
        g.typed(me, "civic:appliesFrom", f.get("starts"), "xsd:date")
        g.typed(me, "civic:appliesUntil", f.get("ends"), "xsd:date")
        g.typed(me, "civic:readOn", f["collected"], "xsd:date")
        g.typed(me, "civic:checkedOn", f["checked"], "xsd:date")
        g.typed(me, "civic:draft", "true" if f["id"] in waiting else "false", "xsd:boolean")
        g.text(me, "civic:state", f["state"])
        g.text(me, "civic:quote", f.get("quote"), language)
        for x in f["from"]:
            g.link(me, "prov:wasDerivedFrom", node(x))
        for x in f["depends"]:
            g.link(me, "civic:dependsOn", node(x))
        if re.match(r"[a-z][a-z0-9+.-]*:\S", f["source"], re.I):
            source = safe(f["source"])
            g.link(me, "dct:source", source)
            # Open licences ask for the source and the day it was last updated: both travel with the facts.
            terms = known.get(f["source"], {})
            g.text(source, "dct:rights", terms.get("licence"))
            g.text(source, "dct:creator", terms.get("publisher"))
            g.typed(source, "dct:modified", updated.get(f["source"]), "xsd:date")
            if terms.get("licence_url"):
                g.link(source, "dct:license", safe(terms["licence_url"]))
        else:
            g.text(me, "dct:source", f["source"])
        # A link written next to a fact comes from it, and shares its condition.
        targets = [to for to in by_term.get((subject, term), ()) if slug(f["value"]) == to.partition("/")[2]]
        for to in targets:
            g.link(me, "civic:object", node(to))
            if not when and f["state"] in IN_FORCE:
                direct(subject, term, to)

        # The European view of the same fact
        if subject not in classes or f["state"] not in IN_FORCE:
            continue
        text = f"{f['value']} ({when})" if when else f["value"]
        for i, r in enumerate(rules_of(mapping, term, kinds[subject])):
            if r.get("inverse") or not r.get("value") or not when and any(classes.get(to) == r["class"] for to in targets):
                if not r.get("class") and not r.get("inverse"):
                    g.text(node(subject), r["property"], text, language)
                    projected += 1
                continue
            it = me + (f".cpsv-{i + 1}" if i else ".cpsv")
            g.link(node(subject), r["property"], it)
            g.link(it, "rdf:type", full(r["class"]))
            g.link(it, "prov:wasDerivedFrom", me)
            g.text(it, "dct:identifier", f"{model['scope']}:{f['id']}")
            g.text(it, r["value"], text, language)
            if r.get("label"):
                g.text(it, r["label"], report["words"].get(term, {}).get("label") or term.replace("_", " "), language)
            projected += 1
    for a, w, to in sorted(links):
        if (a, w) not in backed:
            direct(a, w, to)
    return g, {"services": list(classes.values()).count("cpsv:PublicService"), "facts": sum(not f.get("shared") for f in report["facts"]), "held_back": len(whole["facts"]) - len(report["facts"]), "european": projected, "triples": len(g.triples)}


def export(folder, out, day=None, parents=(), drafts=False, start=None):
    out = Path(out)
    if out.resolve() == folder.root.resolve():
        raise ValueError("The output folder must differ from the source folder")
    g, counts = graph_of(folder, day, parents, drafts, start)
    out.mkdir(parents=True, exist_ok=True)
    (out / "civic.ttl").write_text(turtle(g), "utf-8")
    (out / "civic.jsonld").write_text(jsonld(g), "utf-8")
    return counts
