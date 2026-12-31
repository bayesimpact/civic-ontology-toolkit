"""Plan CPSV-AP evidence collection from a folder's own vocabulary."""
from collections import defaultdict
import re

from . import markdown
from .evidence import digest, fingerprint

SERVICE = "cpsv:PublicService"
BODY = "cv:PublicOrganisation"
AREA = "dct:Location"
PURPOSE = "dct:description"
RESPONSIBLE = "cv:hasCompetentAuthority"
TERRITORY = "dct:spatial"

GUIDE = """Prioritise the service fields below in the same response, using local names.
For each service describe what it lets a person do. Never repeat the title as a description.
Only name a specific public organisation if the text assigns it legal responsibility.
A contact point, operator, intake desk, author, role or web domain is not proof.
Use its exact name as subject of the territorial jurisdiction claim. Also give a
claim about the named territory so that the link resolves. Do not invent a territory
from an address. Separate conditional responsibilities by case. Copy the object
and any condition verbatim within the quote. Include both subjects and objects
for authority and territorial links. Cite the wording assigning responsibility. Leave unsupported fields empty by
omitting the claim. Never invent an entity to complete a chain."""


def plan(folder, schema=None):
    from .rdf import checked_mapping
    document = markdown.read(schema or folder.path("ONTOLOGY.md").read_text("utf-8"))
    tables = document["tables"]
    mapping = checked_mapping(folder.read("cpsv-ap.json", {}), tables)
    classes = {name: item["class"] for name, item in mapping.get("types", {}).items()}
    wanted = {SERVICE: {PURPOSE: None, RESPONSIBLE: BODY}, BODY: {TERRITORY: AREA}}
    relations = {r["relation"] for r in tables.get("relations", [])}
    fields = {k: {} for k, c in classes.items() if c in wanted}
    if SERVICE not in classes.values():
        raise ValueError("cpsv-ap.json must map at least one cpsv:PublicService type")
    for word, rules in mapping.get("terms", {}).items():
        for rule in rules:
            for kind in rule["on"]:
                p = rule["property"]
                if p == RESPONSIBLE and (rule.get("inverse") or classes.get(kind) != SERVICE):
                    raise ValueError(f"{word}: use an explicit service to authority link")
                if p not in wanted.get(classes.get(kind), {}) or rule.get("inverse"):
                    continue
                target = wanted[classes[kind]][p]
                if (rule.get("class") != target or rule.get("value") or
                        (target and (word not in relations or target not in classes.values()))):
                    raise ValueError(f"{word}: expected {p} to use {target or 'a literal'}")
                fields[kind].setdefault(p, []).append(word)
    missing = [f"{k} -> {p}" for k in fields for p in wanted[classes[k]] if p not in fields[k]]
    if missing:
        raise ValueError("Incomplete service mapping: " + ", ".join(missing))
    language = document["head"].get("language", "en")
    return {"language": language.lower().split("-")[0], "types": classes, "fields": fields, "mapping": fingerprint(mapping)}


def supported(prop, item, quote, language):
    """Conservative screening, never a legal determination."""
    if item["object"] not in quote or item["conditions"] not in quote or not 15 <= len(quote) <= 300:
        return False
    if prop == PURPOSE:
        return item["object"].strip().casefold() != item["subject"].strip().casefold()
    if item["subject"].casefold() not in quote.casefold():
        return False
    if prop == RESPONSIBLE and language in {"fr", "en"}:
        # A desk alone cannot prove responsibility. Other wordings require review.
        return bool(re.search(r"\b(?:compétent(?:e|es|s)?|compétence|responsable(?:s)?|responsabilité|"
                              r"responsible|responsibility|competent authority|statutory duty)\b", quote, re.I))
    return True


def examine(report, capture, profile):
    """No automatic decisions. Keep unresolved services visible even if a field failed."""
    fields, types = profile["fields"], profile["types"]
    if capture.get("sha256") != digest(capture["text"]):
        raise ValueError("source_changed")
    subjects = defaultdict(lambda: defaultdict(list))
    kept = []
    for i, item in enumerate(report["items"]):
        if item["kind"] != "claim":
            kept.append(item)
            continue
        kind, subject = item["subject_type"], item["subject"]
        rows = subjects[(kind, subject)]
        prop = next((p for p, words in fields.get(kind, {}).items() if item["relation"] in words), None)
        if prop:
            anchors = []
            for proof in item["evidence"]:
                quote = capture["text"][proof["start"]:proof["end"]]
                if supported(prop, item, quote, profile["language"]):
                    anchors.append(proof)
            if not anchors:
                report["rejected"].append({"item": i, "reason": "unsubstantiated_service_field"})
                continue
            item["evidence"] = anchors
            rows[prop].append(item)
        rows["claims"].append(item)
        kept.append(item)
    report["items"] = kept
    areas = {s for (k, s), rows in subjects.items() if types.get(k) == AREA and rows["claims"]}
    bodies = defaultdict(list)
    for (kind, name), rows in subjects.items():
        if types.get(kind) == BODY:
            bodies[name].extend(rows[TERRITORY])
    services = []
    for (kind, name), rows in subjects.items():
        if types.get(kind) != SERVICE:
            continue
        missing = [p for p in (PURPOSE, RESPONSIBLE) if not rows[p]]
        links = rows[RESPONSIBLE]
        if any(not bodies[x["object"]] or any(t["object"] not in areas for t in bodies[x["object"]]) for x in links):
            missing.append(TERRITORY)
        conditional = any(x["conditions"] or any(t["conditions"] for t in bodies[x["object"]]) for x in links)
        services.append(dict(type=kind, subject=name, missing=missing, conditional=conditional,
                             claims=[x["id"] for x in rows["claims"]]))
    report["cpsv"] = dict(mapping=profile["mapping"], services=services, status="needs_review")
    return report
