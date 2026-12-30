"""A model in, a report out: every fact with its source, dates, state, the pages that show it and what depends on it.

Same input, same output. No language model, no network, no clock: the caller gives the day.
"""
from datetime import date, timedelta
import re

from .markdown import REF

STATES = ["missing", "conflict", "differs", "dependency", "ended", "due", "undated", "coming", "current", "archive"]
OPEN = {"missing", "conflict", "differs", "dependency", "due", "undated"}  # the states that ask someone to act
UNSET = object()


def is_day(text):
    try:
        return bool(re.fullmatch(r"\d{4}-\d\d-\d\d", text or "")) and bool(date.fromisoformat(text))
    except ValueError:
        return False


def plus(day, n):
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def refs(text):
    return REF.findall(str(text or ""))


def unique(items):
    return list(dict.fromkeys(items))


def first(key, *levels):
    return next((x[key] for x in levels if key in x), UNSET)


def fingerprint(text):
    """Short and stable. It only tells whether a set of values moved. It is no security feature."""
    a, b = 0x811C9DC5, 0x1000193
    for c in text:
        a, b = ((a ^ ord(c)) * 16777619) & 0xFFFFFFFF, ((b + ord(c)) * 2246822519) & 0xFFFFFFFF
    return f"{a:08x}{b:08x}"


def count(facts):
    states = [f["state"] for f in facts]
    return {"facts": len(states), "open": sum(s in OPEN for s in states), **{s: states.count(s) for s in STATES}}


def compile(model, day, lock=None, parents=()):
    """The report. `lock` is what the last sync recorded, `parents` the published reports of the levels above.

    A reference that is not held here is looked up above, so each fact is held once, at the level that knows it.
    """
    if not is_day(day):
        raise ValueError("The day is required, as YYYY-MM-DD")
    held, errors, entities, facts, above = (lock or {}).get("facts", {}), [], {}, {}, {}
    for p in parents:
        for f in p["facts"]:
            above.setdefault(f["id"], {**f, "scope": f.get("scope") or p.get("scope")})
    for e in model["entities"]:
        if e["id"] in entities:
            errors.append(f"Two entities named {e['id']}")
        entities[e["id"]] = e
        if model["types"] and e["type"] not in model["types"]:
            errors.append(f"{e['id']}: unknown type {e['type']}")
        for f in e["facts"]:
            fid = f"{e['id']}#{f['name']}"
            if not re.fullmatch(r"[\w./-]+#[\w.-]+", fid):
                errors.append(f"Unreadable name: {fid}")
            if fid in facts:
                errors.append(f"Two facts named {fid}")
            facts[fid] = {**f, "id": fid, "entity": e}
    entities_above = {k.split("#")[0] for k in above}

    done = {}

    def value(fid, path=()):
        if fid in done:
            return done[fid]
        if fid not in facts:
            return above.get(fid, {}).get("value")
        if fid in path:
            errors.append(f"Loop: {' > '.join([*path, fid])}")
            return ""
        done[fid] = REF.sub(lambda m: value(m[1], (*path, fid)) or "", str(facts[fid].get("value") or ""))
        return done[fid]

    def known(fid):
        return fid in facts or fid in above

    used, impacts, pages = {}, {}, []
    for p in model.get("pages", []):
        cites = unique([*p.get("cites", []), *refs(p.get("text"))])
        for fid in cites:
            if known(fid):
                used.setdefault(fid, []).append(len(pages))
            else:
                errors.append(f"{p['url']} cites {fid}, which does not exist")
        pages.append({"url": p["url"], "title": p.get("title") or p["url"], "cites": cites, **({"collected": p["collected"]} if p.get("collected") else {})})
    relations = []
    for e in model["entities"]:
        for r in e.get("relations", []):
            if r["to"] not in entities and r["to"] not in entities_above:
                errors.append(f"{e['id']} is linked to {r['to']}, which does not exist")
            if model.get("relations") and r["word"] not in model["relations"]:
                errors.append(f"{e['id']}: unknown relation {r['word']}")
            relations.append({"from": e["id"], "word": r["word"], "to": r["to"]})

    def basis_of(f):
        """What a fact stood on when it was last checked. An entity stands for all its facts and links."""
        def one(d):
            if "#" in d:
                return f"{d}={value(d) or ''}"
            own = [f"{x}={value(x)}" for x, y in facts.items() if y["entity"]["id"] == d and x != f["id"]]
            up = [f"{x}={y['value']}" for x, y in above.items() if x.startswith(f"{d}#")]
            return "\n".join(sorted([*own, *up, *(f"{r['word']}>{r['to']}" for r in relations if r["from"] == d)]))
        return fingerprint("\n\n".join(one(d) for d in f["depends"])) if f.get("depends") else ""

    def link(fid, by):
        if by not in impacts.setdefault(fid, []):
            impacts[fid].append(by)

    out, made = [], set()
    for fid, f in facts.items():
        e, t, v, cited, depends = f["entity"], model["types"].get(f["entity"]["type"], {}), value(fid), refs(f.get("value")), f.get("depends", [])
        errors += [f"{fid} uses {r}, which does not exist" for r in cited if not known(r)]
        errors += [f"{fid} depends on {d}, which does not exist" for d in depends if not (known(d) if "#" in d else d in entities or d in entities_above)]
        errors += [f"{fid}: {k} is not a past date ({f[k]})" for k in ("collected", "checked") if f.get(k) and (not is_day(f[k]) or f[k] > day)]
        errors += [f"{fid}: {k} is not a date ({f[k]})" for k in ("starts", "ends") if f.get(k) and not is_day(f[k])]
        starts, ends = (f[k] if is_day(f.get(k) or "") else "" for k in ("starts", "ends"))
        if starts and ends and ends < starts:
            errors.append(f"{fid} ends before it starts")
        for d in cited:
            link(d, fid)
        for d in depends:
            for x in [d] if "#" in d else [k for k in facts if k.startswith(f"{d}#") and k != fid]:
                link(x, fid)
        every, last = first("every", f, e, t, model), max(f.get("collected") or "", f.get("checked") or "")
        following = plus(last, every) if every is not UNSET and every and is_day(last) else None
        # A rule can be postponed until the last day: read it again on the eve of its start, and before it ends.
        if following:
            following = min([following, *([plus(starts, -1)] if starts and last < plus(starts, -1) else []), *([ends] if ends and last < ends else [])])
        was, basis = held.get(fid), basis_of(f)
        # A value made only of references has no source of its own: it is as fresh as what it cites.
        if cited and not f.get("source") and not last:
            made.add(fid)
        state = ("missing" if not v else "conflict" if f.get("conflict") else "differs" if (was or {}).get("proposed") or f.get("moved")
                 else "dependency" if was and basis and was.get("basis") != basis else "ended" if ends and ends < day
                 else ("coming" if starts > day else "current") if fid in made or following and following >= day
                 else "archive" if every is None else "due" if following else "undated")
        holder = first("holder", f, e, t)
        out.append({
            "id": fid, "entity": e["id"], "name": f["name"], "value": v, "source": f.get("source") or e.get("source") or "",
            "collected": f.get("collected", ""), "checked": f.get("checked", ""), "every": None if every is UNSET else every,
            "next": day if state in ("dependency", "differs") else following, "state": state, "changed": (was or {}).get("changed", ""),
            "holder": "" if holder is UNSET else holder, "from": cited, "depends": depends, "basis": basis,
            **({"condition": f["condition"]} if f.get("condition") else {}), **({"starts": starts} if starts else {}), **({"ends": ends} if ends else {}), **({"quote": f["quote"]} if f.get("quote") else {}),
            **({"proposed": was["proposed"]} if was and was.get("proposed") else {}), **({"same": f["same"]} if f.get("same") else {}),
            **({"draft": True} if e.get("draft") or f.get("status") == "draft" else {}),
            **({"internal": True} if (f.get("visibility") or e.get("visibility")) == "internal" or t.get("personal") else {}),
        })
    # A fact made from others is never fresher than they are.
    by = {f["id"]: f for f in out}

    def settle(f, seen):
        if f["id"] in made and f["id"] not in seen:
            seen.add(f["id"])
            for r in f["from"]:
                state = settle(by[r], seen) if r in by else above.get(r, {}).get("state")
                if state and STATES.index(state) < STATES.index(f["state"]):
                    f["state"] = state
            f["next"] = min(filter(None, ((by.get(r) or above.get(r, {})).get("next") for r in f["from"])), default=None)
            # It applies while everything it is made of applies.
            for k, pick in (("starts", max), ("ends", min)):
                days = [d for d in (f.get(k), *((by.get(r) or above.get(r, {})).get(k) for r in f["from"])) if d]
                if days:
                    f[k] = pick(days)
        return f["state"]

    for f in out:
        settle(f, set())
    shared = [{**f, "shared": True} for f in above.values() if f["id"] in used or f["id"] in impacts]
    everything = [{**f, "pages": used.get(f["id"], []), "impacts": sorted(impacts.get(f["id"], []))} for f in [*out, *shared]]
    errors += [f"{f['id']} is held here and at the level above ({above[f['id']]['scope']})" for f in out if f["id"] in above]
    return {
        "civic_ontology": 1, "scope": model["scope"], "name": model["name"], **{k: model[k] for k in ("url", "labels") if model.get(k)},
        "day": day, "errors": unique(errors), "counts": count(everything), "entities": [{k: e[k] for k in ("id", "type", "name")} for e in model["entities"]],
        "types": model["types"], "words": {**model.get("properties", {}), **model.get("relations", {})}, "facts": everything, "relations": relations, "pages": pages,
    }


def impact_of(report, ids):
    """Everything a set of changed facts reaches: facts made from them, facts to check again, pages to rebuild."""
    by, recomputed, check, pages, queue, seen = {f["id"]: f for f in report["facts"]}, set(), set(), set(), list(ids), set()
    while queue:
        fid = queue.pop(0)
        if fid not in by or fid in seen:
            continue
        seen.add(fid)
        pages.update(by[fid]["pages"])
        # A made fact changes with its source, so its own dependents follow. A dependent fact waits for someone to look.
        for x in by[fid]["impacts"]:
            if x in by and fid in by[x]["from"]:
                recomputed.add(x)
                queue.append(x)
            else:
                check.add(x)
    return {"recomputed": sorted(recomputed - set(ids)), "check": sorted(check - set(ids)), "pages": sorted(report["pages"][p]["url"] for p in pages)}


def sync(model, day, lock=None, parents=()):
    """Compare the facts with the last recorded state, record the new one and say what the changes trigger.

    It works from the values themselves, so an edit made by hand in a Markdown file counts like any other.
    """
    lock = lock or {"facts": {}}
    now, following, changed, added = compile(model, day, lock, parents), {}, [], []
    if now["errors"]:
        raise ValueError("\n".join(now["errors"]))
    for f in now["facts"]:
        fid, was = f["id"], lock["facts"].get(f["id"])
        moved = was is not None and was["value"] != f["value"]
        checked = was is not None and f["checked"] > was.get("checked", "")
        if was is None:
            added.append(fid)
        if moved:
            changed.append(fid)
        # A new value, a new check or a new list of dependencies means that someone looked at this fact again.
        looked = was is None or moved or checked or f["depends"] != was.get("depends", [])
        following[fid] = {
            "value": f["value"], **({"checked": f["checked"]} if f["checked"] else {}),
            **({"depends": f["depends"], "basis": f["basis"] if looked else was.get("basis")} if f["depends"] else {}),
            **({"changed": day} if moved else {"changed": was["changed"]} if was and was.get("changed") else {}),
            **({"proposed": was["proposed"]} if was and was.get("proposed") and not moved and not checked else {}),
        }
    new = {"civic_ontology": 1, "facts": following}
    report = compile(model, day, new, parents)
    return {"report": report, "lock": new, "changed": changed, "added": added, "removed": [x for x in lock["facts"] if x not in following], "impact": impact_of(report, changed)}


def observe(report, observations, accept=lambda fact, seen: False):
    """What a new collection says about known facts, as edits to make in the files.

    A same value renews the reading date. Another value waits for a decision, unless `accept` says it can be taken as is.
    """
    by, edits, proposed, unknown, seen, conflicts = {f["id"]: f for f in report["facts"]}, [], {}, [], {}, []
    for o in observations:
        f = by.get(o["fact"])
        if not f or f.get("shared"):
            unknown.append(o)
            continue
        if not is_day(o.get("collected")) or not o.get("source"):
            raise ValueError(f"An observation needs a source and a date: {o['fact']}")
        seen.setdefault(o["fact"], []).append(o)
    for fid, l in seen.items():
        f, values, o = by[fid], unique(x["value"] for x in l), max(l, key=lambda x: x["collected"])
        if len(values) > 1:
            conflicts.append({"fact": fid, "values": [{k: x[k] for k in ("value", "source", "collected")} for x in l]})
            proposed[fid] = {"value": " / ".join(values), "source": " ".join(x["source"] for x in l), "collected": o["collected"]}
        elif o["value"] == f["value"]:
            edits.append({"fact": fid, "patch": {"collected": o["collected"], **({} if f["source"] else {"source": o["source"]})}})
        elif o["value"] and accept(f, o):
            edits.append({"fact": fid, "patch": {k: o[k] for k in ("value", "source", "collected")}})
        else:
            proposed[fid] = {"value": o["value"] or "", "source": o["source"], "collected": o["collected"]}
    return {"edits": edits, "proposed": proposed, "conflicts": conflicts, "unknown": unknown}


def plan(report, within=0):
    """What to read again now, by source. This is what a crawler takes as its work list."""
    limit, out = plus(report["day"], within), {}
    for f in report["facts"]:
        if f.get("shared") or (f["state"] not in OPEN and not (f["next"] and f["next"] <= limit)):
            continue
        x = out.setdefault(f["source"] or "", {"source": f["source"] or "", "facts": [], "reasons": set()})
        x["facts"].append(f["id"])
        x["reasons"].add(f["state"] if f["state"] in OPEN else "soon")
    rank = {s: i for i, s in enumerate(["soon", *STATES])}
    lines = [{**x, "reasons": sorted(x["reasons"], key=rank.get)} for x in out.values()]
    return sorted(lines, key=lambda x: (rank[x["reasons"][0]], -len(x["facts"])))


def turns(report, within=0):
    """What the calendar changes: the values that end, those that start, the facts to look at and the pages to rebuild, by day.

    A value that has already ended is listed as long as a page or another fact still uses it.
    """
    limit, out = plus(report["day"], within), {}
    for f in report["facts"]:
        for k, d in (("starts", f.get("starts")), ("ends", f.get("ends") and plus(f["ends"], 1))):
            if d and (report["day"] < d <= limit or k == "ends" and d <= report["day"] and (f["pages"] or f["impacts"])):
                out.setdefault(d, {"starts": [], "ends": []})[k].append(f["id"])
    return [{"day": d, "starts": sorted(x["starts"]), "ends": sorted(x["ends"]), **impact_of(report, [*x["starts"], *x["ends"]])} for d, x in sorted(out.items())]


def copies(model, report):
    """Pages that spell a value out instead of citing it. These copies are the ones a change would miss."""
    values, out = {}, []
    for f in report["facts"]:
        if len(f["value"]) > 5 and not f["from"]:
            values.setdefault(f["value"], []).append(f["id"])
    for v, ids in values.items():
        numbers = re.fullmatch(r"[0-9\s.+()-]{8,}", v)
        body = "[ .\u00a0-]?".join(re.sub(r"[^0-9]", "", v)) if numbers else re.escape(v)
        pattern = re.compile(rf"(?<![A-Za-z0-9_/=:+]){body}(?![A-Za-z0-9_])")
        for p in model.get("pages", []):
            n = len(pattern.findall(p.get("text") or ""))
            if n:
                out.append({"value": v, "facts": ids, "page": p["url"], "times": n, "pattern": pattern})
    return out


def publish(report):
    """What can leave the team: no draft, no internal or personal fact, no holder, no pending proposal."""
    facts = [f for f in report["facts"] if not f.get("internal") and not f.get("draft")]
    kept, entities, hidden = {f["id"] for f in facts}, {f["entity"] for f in facts}, {"holder", "proposed", "basis", "internal", "draft"}
    clean = [{**{k: v for k, v in f.items() if k not in hidden}, "state": "due" if f["state"] == "differs" else f["state"],
              "impacts": [x for x in f["impacts"] if x in kept], "from": [x for x in f["from"] if x in kept],
              "depends": [x for x in f["depends"] if x in (kept if "#" in x else entities)]} for f in facts]
    return {
        **report, "errors": [], "facts": clean, "counts": count(clean), "entities": [e for e in report["entities"] if e["id"] in entities],
        "types": {k: {a: b for a, b in t.items() if a != "holder"} for k, t in report["types"].items() if not t.get("personal")},
        "relations": [r for r in report["relations"] if r["from"] in entities and r["to"] in entities],
        "pages": [{**p, "cites": [c for c in p["cites"] if c in kept]} for p in report["pages"]],
    }


def gather(reports, name, scope, day):
    """Several published reports to the level above: one line per level, and the facts two of them hold separately.

    Two facts are the same when their name and value agree, or their `same` key when an adapter gives one.
    """
    held, levels = {}, []
    for r in reports:
        names = {e["id"]: e["name"] for e in r["entities"]}
        for f in r["facts"]:
            if f.get("shared") or not (f.get("same") or len(f["value"]) > 5):
                continue
            x = held.setdefault((f["name"], f.get("same") or f["value"]), {
                "name": f["name"], "value": names.get(f["entity"]) if f.get("same") else f["value"], "source": f["source"] if f.get("same") else "", "at": {}})
            x["at"][r["scope"]] = f["id"]
        due = {}
        for f in r["facts"]:
            if f["state"] == "current" and f["next"]:
                due[f["next"]] = due.get(f["next"], 0) + 1
        levels.append({
            "scope": r["scope"], "name": r["name"], "url": r.get("url", ""), "day": r["day"], "pages": len(r["pages"]), "due": due, "counts": r["counts"],
            "collected": max((f["collected"] for f in r["facts"] if f["collected"]), default=""), "next": min((f["next"] for f in r["facts"] if f["next"]), default="")})
    repeated = [{**{k: v for k, v in x.items() if k != "at"}, "levels": [{"scope": s, "id": i} for s, i in x["at"].items()]} for x in held.values() if len(x["at"]) > 1]
    return {
        "civic_ontology": 1, "name": name, "scope": scope, "day": day, "levels": levels, "repeated": sorted(repeated, key=lambda x: -len(x["levels"])),
        "counts": {k: sum(l["counts"].get(k, 0) for l in levels) for k in ("facts", "open", *STATES)},
    }
