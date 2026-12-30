"""Coherence: what looks wrong in the facts themselves. Each line is a question for a person, never an automatic correction."""
from difflib import SequenceMatcher
import re

from .evidence import announced, numbers, said
from .hold import base

MEANING = {
    "unknown_term": "The fact uses a name the vocabulary does not declare.",
    "wrong_type": "The vocabulary does not expect this property on this type.",
    "two_values": "Two values under the same condition and at the same time, where one is expected.",
    "date_not_held": "The proof says from when or until when it applies, and the fact does not hold that day.",
    "ended_in_use": "The value has ended, and a page or another fact still uses it.",
    "several_values_in_quote": "The proof gives several numbers. Check that the condition says which one applies.",
    "value_not_in_quote": "A number of the value is missing from its proof.",
    "same_thing_twice": "Two names that may mean the same thing.",
    "no_source": "Nothing says where this was read.",
}
UNIT = r"(\d+(?:[.,]\d+)?)\s*(€|%|ans?|mois|jours?|heures?|semaines?|years?|months?|days?|hours?|weeks?)(?!\w)"


def _rivals(value, quote):
    """Other numbers of the same unit in the proof, when the value holds one of them."""
    clean = re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}(?!\d))", "", quote).casefold()
    found = [(n, u.rstrip("s")) for n, u in re.findall(UNIT, clean)]
    own = numbers(value)
    units = {u for n, u in found if n in own}
    return sorted({n for n, u in found if u in units and n not in own})


def _together(a, b):
    """Do these two facts apply on a same day?"""
    return (a.get("starts") or "") <= (b.get("ends") or "9") and (b.get("starts") or "") <= (a.get("ends") or "9")


def coherence(folder, day=None):
    model, report = folder.model(), folder.report(day)
    properties, relations, types = model["properties"], model["relations"], {e["id"]: e["type"] for e in model["entities"]}
    out, seen = [], {}

    def flag(kind, *facts, note=""):
        out.append({"kind": kind, "facts": list(facts), "note": note})

    for f in report["facts"]:
        name, quote = base(f["name"]), f.get("quote", "")
        if f.get("shared"):
            continue
        term = properties.get(name) or relations.get(name)
        if properties and not term:
            flag("unknown_term", f["id"], note=name)
        elif term and term.get("on") and types[f["entity"]] not in term["on"]:
            flag("wrong_type", f["id"], note=f"{name} on {types[f['entity']]}")
        if not f["source"] and not f["from"]:
            flag("no_source", f["id"])
        if f["state"] == "ended" and (f["pages"] or any(f["id"] in x["from"] for x in report["facts"])):
            flag("ended_in_use", f["id"], note=", ".join(report["pages"][p]["url"] for p in f["pages"]))
        if quote:
            missing, rivals = numbers(f["value"]) - numbers(quote), _rivals(f["value"], quote)
            if missing:
                flag("value_not_in_quote", f["id"], note=", ".join(sorted(missing)))
            days = [d for d in announced(quote) if d > f["collected"]]
            if days and not (f.get("starts") or f.get("ends")):
                flag("date_not_held", f["id"], note=", ".join(days))
            if rivals:
                flag("several_values_in_quote", f["id"], note=f"{f['value']} [{f.get('condition') or 'no condition'}], also {', '.join(rivals)}")
        if properties.get(name, {}).get("values") == "one":
            # A value that ends before the next one starts is a succession. It is not a contradiction.
            same = seen.setdefault((f["entity"], name, said(f.get("condition"))), [])
            other = next((x for x in same if said(x["value"]) != said(f["value"]) and _together(x, f)), None)
            if other:
                flag("two_values", other["id"], f["id"], note=f"{other['value']} / {f['value']}")
            same.append(f)
    entities = model["entities"]
    for i, a in enumerate(entities):
        for b in entities[i + 1:]:
            if a["type"] == b["type"] and SequenceMatcher(None, said(a["name"]), said(b["name"])).ratio() > .88:
                flag("same_thing_twice", a["id"], b["id"], note=f"{a['name']} / {b['name']}")
    return out
