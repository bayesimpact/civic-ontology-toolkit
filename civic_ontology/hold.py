"""Hold: checked claims become facts in Markdown files, each with its proof, its condition and its date.

An accepted claim is a fact. With `draft`, a claim nobody has read is held too, marked as a draft and never published.
"""
import re
import unicodedata

from . import markdown, review
from .evidence import said
from .extract import quote_of


def slug(text, size=60):
    text = unicodedata.normalize("NFD", text.casefold().replace("œ", "oe").replace("æ", "ae"))
    text = re.sub(r"[^a-z0-9]+", "-", "".join(c for c in text if not unicodedata.combining(c))).strip("-")
    return text if len(text) <= size else text[:size].rsplit("-", 1)[0]


def base(name):
    """a_pour_delai-2 is the second value of a_pour_delai."""
    return re.sub(r"-\d+$", "", name)


def hold(folder, draft=False):
    """Write what is new. A fact already in the files keeps its name, its row and every hand edit."""
    model, captures = folder.model(), folder.captures
    language, relations = model.get("language", "en"), model["relations"]
    entities = {e["id"]: e for e in model["entities"]}
    added, confirmed, waiting, skipped, links = [], [], 0, 0, []
    versions = {key: c["sha256"] for key, c in folder.claims.items()}
    for x in review.items(folder):
        decision, capture = (x["review"] or {}).get("decision"), captures.get(x["document"])
        if decision == "reject" or (not decision and not draft):
            skipped, waiting = skipped + (decision == "reject"), waiting + (not decision)
            continue
        if not capture or capture["sha256"] != versions[x["document"]]:
            waiting += 1  # the page changed since it was extracted
            continue
        final = {k: (x["review"] or {}).get(r) or x[f] for k, r, f in (("value", "value", "object"), ("condition", "conditions", "conditions"))}
        kind, quote = x["subject_type"] or "subject", quote_of(x, capture)
        id = f"{kind}/{slug(x['subject'])}"
        fact = {"name": x["relation"], **final, "quote": quote, "source": capture["url"], "collected": capture["captured_at"][:10],
                **({"checked": x["review"]["day"]} if decision else {"status": "draft"})}
        e = entities.get(id)
        twin = next((f for f in (e or {"facts": []})["facts"] if base(f["name"]) == x["relation"] and (said(f["value"]), said(f.get("condition"))) in
                     {(said(final["value"]), said(final["condition"])), (said(x["object"]), said(x["conditions"]))}), None)
        if twin:
            if decision and twin.get("status") == "draft":
                patch = {k: v for k, v in {**final, "checked": x["review"]["day"], "status": ""}.items() if k != "condition" or v or twin.get("condition")}
                folder.write(e["path"], markdown.edit(folder.path(e["path"]).read_text("utf-8"), twin["name"], patch))
                twin |= {**final, "status": ""}
                confirmed.append(f"{id}#{twin['name']}")
            continue
        if not e:
            e = entities[id] = {"id": id, "type": kind, "name": x["subject"], "path": f"facts/{kind}/{slug(x['subject'])}.md", "facts": []}
            fact_source, fact["source"] = fact["source"], ""
            folder.write(e["path"], markdown.entity({"id": id, "type": kind, "name": x["subject"].replace("\n", " "), "source": fact_source}, [fact], language=language))
            e["source"] = fact_source
        else:
            taken = [int(n[1]) for f in e["facts"] if base(f["name"]) == x["relation"] for n in [re.search(r"-(\d+)$", f["name"])] if n]
            if any(base(f["name"]) == x["relation"] for f in e["facts"]):
                fact["name"] = f"{x['relation']}-{max(taken, default=1) + 1}"
            if fact["source"] == e.get("source"):
                fact["source"] = ""
            folder.write(e["path"], markdown.append(folder.path(e["path"]).read_text("utf-8"), fact))
        e["facts"].append(fact)
        added.append(f"{id}#{fact['name']}")
        if x["relation"] in relations:
            links.append((id, x["relation"], slug(final["value"])))
    return {"added": added, "confirmed": confirmed, "waiting": waiting, "rejected": skipped, "linked": _link(folder, links)}


def _link(folder, wanted):
    """When the object of a relation is itself an entity, write the link between the two."""
    model, done = folder.model(), []
    names = {}
    for e in model["entities"]:
        names.setdefault(e["id"].split("/", 1)[1], []).append(e["id"])
    by = {e["id"]: e for e in model["entities"]}
    for id, word, target in dict.fromkeys(wanted):
        if len(names.get(target, [])) != 1 or names[target][0] == id or any(r == {"word": word, "to": names[target][0]} for r in by[id]["relations"]):
            continue
        to, path = names[target][0], by[id]["path"]
        text = folder.path(path).read_text("utf-8")
        head = "" if by[id]["relations"] else "\n## Relations\n\n| Relation | {} |\n|---|---|\n".format("Vers" if model.get("language", "en").startswith("fr") else "To")
        folder.write(path, text.rstrip("\n") + "\n" + head + f"| {word} | {to} |\n")
        by[id]["relations"].append({"word": word, "to": to})
        done.append(f"{id} {word} {to}")
    return done
