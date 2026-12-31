"""Watch: what a new reading of the pages changes, without a model whenever possible.

A fact whose quote is still in the page is still supported, so its reading date moves. When the quote is gone, a person looks.
Only a page that changed goes back to a model.
"""
from .engine import impact_of
from .folder import vocabulary_of
from . import service_profile
from .extract import align, ask_each, check
from .induce import compare
from .evidence import said
from . import markdown, review


def refresh(folder, day=None):
    """Compare the facts with the latest captures. Returns what was renewed, what is no longer said, and the pages to extract again."""
    captures, before = {c["url"]: c for c in folder.captures.values()}, {f["id"]: f["collected"] for f in folder.report(day)["facts"]}
    observations = [
        {"fact": f["id"], "value": f["value"] if align(c["text"], f["quote"]) else "", "source": c["url"], "collected": c["captured_at"][:10]}
        for f in folder.report(day)["facts"] if f.get("quote") and not f.get("shared") for c in [captures.get(f["source"])] if c]
    seen = folder.observe(observations, day=day)
    claims = folder.claims
    return {"renewed": [e["fact"] for e in seen["edits"] if e["patch"]["collected"] != before[e["fact"]]], "gone": sorted(seen["proposed"]), "impact": impact_of(seen["sync"]["report"], list(seen["proposed"])),
            "extract": [c["id"] for c in captures.values() if claims.get(c["id"], {}).get("sha256") != c["sha256"]]}


def _match(old, new):
    """Pair two extractions of one page: same claim, then same relation on the same passage."""
    left, pairs = list(new), []
    for test in (lambda a, b: a["key"] == b["key"],
                 lambda a, b: a["relation"] == b["relation"] and said(a["object"]) == said(b["object"]) and _overlap(a, b),
                 lambda a, b: a["relation"] == b["relation"] and _overlap(a, b)):
        for a in [x for x in old if not any(x is p[0] for p in pairs)]:
            b = next((x for x in left if test(a, x)), None)
            if b:
                left.remove(b)
                pairs.append((a, b))
    return pairs, [x for x in old if not any(x is p[0] for p in pairs)], left


def _overlap(a, b):
    return any(x["start"] < y["end"] and y["start"] < x["end"] for x in a["evidence"] for y in b["evidence"])


def regenerate(folder, ask, ids=(), schema=None, *, cpsv=False):
    """Extract again and say what would change. Nothing is written in the facts or the claims.

    `schema` is the text of another ONTOLOGY.md, to see what a new vocabulary would give before adopting it.
    """
    current = folder.model()
    after = markdown.model({"ONTOLOGY.md": schema}) if schema else current
    vocabulary = vocabulary_of(after)
    before, decided = {}, {r["key"]: r for r in folder.reviews}
    for x in review.items(folder):
        before.setdefault(x["document"], []).append(x)
    out = {"model": "", "pages": {}, "schema": compare(current, after), "unknown_terms": {}, "returned": []}
    profile = service_profile.plan(folder, schema) if cpsv else None
    for id, capture, claims in ask_each(folder, vocabulary, ask, ids, profile):
        report = check(vocabulary, capture, claims)
        if profile:
            service_profile.examine(report, capture, profile)
        out["model"] = ask.name
        new = [{**{f: i.get(f, "") for f in review.FIELDS}, "key": review.key(id, i), "evidence": i["evidence"]} for i in report["items"] if i["kind"] == "claim"]
        for r in report["rejected"]:
            if r["reason"] == "unknown_relation":
                name = str(claims[r["index"]].get("relation"))
                out["unknown_terms"][name] = out["unknown_terms"].get(name, 0) + 1
        pairs, gone, added = _match(before.get(id, []), new)
        brief = lambda x: {f: x[f] for f in ("key", *review.FIELDS)}
        out["pages"][id] = {
            "same": sum(a["key"] == b["key"] for a, b in pairs), "reworded": sum(a["key"] != b["key"] and said(a["object"]) == said(b["object"]) for a, b in pairs),
            "changed": [{"before": brief(a), "after": brief(b)} for a, b in pairs if said(a["object"]) != said(b["object"])],
            "gone": [brief(x) for x in gone], "added": [brief(x) for x in added], "rejected": len(report["rejected"])}
        out["returned"] += [x["key"] for x in new if decided.get(x["key"], {}).get("decision") == "reject"]
    pages = out["pages"].values()
    out["totals"] = {k: sum(p[k] if isinstance(p[k], int) else len(p[k]) for p in pages) for k in ("same", "reworded", "changed", "gone", "added", "rejected")}
    return out
