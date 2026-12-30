"""The Python engine and the JavaScript one used in web pages must give the same answers."""
import json
from pathlib import Path
import random
import shutil
import subprocess

import pytest

from civic_ontology import engine, markdown

ROOT = Path(__file__).parents[1]
TOWN = ROOT / "examples/valombre"
DAY, LATER = "2026-12-23", "2027-02-12"


def texts(folder):
    return {str(p.relative_to(TOWN)): p.read_text() for p in sorted((TOWN / folder).glob("*.md"))}


def town():
    return {"ONTOLOGY.md": (TOWN / "ONTOLOGY.md").read_text(), **texts("facts")}, texts("pages")


def invented(seed):
    """A random ontology, with references, dependencies, gaps, drafts and dates, some due on the very day. One seed in three also holds mistakes."""
    r, broken = random.Random(seed), seed % 3 == 0
    ids = [f"{r.choice(['place', 'service', 'person'])}/n{i}" for i in range(r.randint(2, 7))]
    names = ["phone", "hours", "délai", "a_pour_montant-2"]
    held = {e: r.sample(names, r.randint(1, 4)) for e in ids}
    before = []  # citing only what is already written keeps a sound ontology free of loops

    def day():
        return r.choice(["", "2026-12-13", "2026-12-01", "2026-11-02", "2026-06-15", *(["2026-02-31"] if broken else [])])

    def start():
        return r.choice(["", "", "", "2026-11-01", "2026-12-23", "2026-12-24", "2027-01-01", "2027-02-12", *(["2026-02-31"] if broken else [])])

    def end():
        return r.choice(["", "", "", "2027-02-12", "2027-03-01", *(["2026-11-30", "2026-12-22", "2026-12-23", "2026-12-31"] if broken else ["2027-02-12"])])

    def fact():
        return f"{r.choice(ids)}#{r.choice(names)}" if broken or not before else r.choice(before)

    def value():
        cited = [f"See {{{{{fact()}}}}}", f"{{{{{fact()}}}}}"] if broken or before else []
        return r.choice(["", "01 99 00 12 34", "9:00 to 17:00", "8 jours \\| 3 mois", "« été »", *cited])

    def stands_on():
        return r.choice(["", "", r.choice(ids), *([fact()] if broken or before else [])])

    head = f"---\ncivic_ontology: 1\nname: T\nscope: t\n{r.choice(['every: 60' + chr(10), ''])}---\n"
    types = "| place | p | 30 | |\n| service | s | | |\n" + ("" if broken and r.random() < .3 else "| person | x | never | yes |\n")
    files = {"ONTOLOGY.md": f"{head}## Types\n| Type | Meaning | Every | Personal |\n|---|---|---|---|\n{types}"}
    for i, e in enumerate(ids):
        rows = ""
        for n in held[e]:
            source, every = r.choice(["", "https://a.example/x", "https://b.example/"]), r.choice(["", "10", "90 jours", "jamais"])
            rows += f"| {n} | {value()} | {source} | {day()} | {day()} | {every} | {stands_on()} | {r.choice(['', '', '', 'internal'])} | {r.choice(['', '', '', 'draft'])} | {r.choice(['', 'under 18'])} | {start()} | {end()} |\n"
            before.append(f"{e}#{n}")
        links = "".join(f"| in | {r.choice(ids)} |\n" for _ in range(r.randint(0, 2)))
        files[f"facts/{i}.md"] = (
            f"---\nid: {e}\n{r.choice(['', 'source: https://c.example/p' + chr(10)])}{r.choice(['', '', 'status: draft' + chr(10)])}---\n"
            f"## Facts\n| Fact | Value | Source | Collected | Checked | Every | Depends on | Visibility | Status | Condition | Applies from | Applies until |\n|{'---|' * 12}\n{rows}\n"
            f"## Relations\n| Relation | To |\n|---|---|\n{links}")
    pages = {f"pages/{i}.md": f"# P{i}\nCall 01.99.00.12.34 or {value()} and 9:00 to 17:00." for i in range(3)}
    return files, pages


def scenario(seed):
    files, pages = town() if seed == 0 else invented(seed)
    lock = {"facts": {}}
    try:  # what an earlier day would have recorded, with one value and one basis moved since
        lock = engine.sync(markdown.model(files, pages), "2026-12-20")["lock"]
        r = random.Random(seed)
        for fid in r.sample(sorted(lock["facts"]), min(2, len(lock["facts"]))):
            lock["facts"][fid]["value"] = "before"
            lock["facts"][fid]["proposed"] = {"value": "x", "source": "s", "collected": DAY}
        for x in lock["facts"].values():
            if "basis" in x and r.random() < .5:
                x["basis"] = "0"
    except ValueError:
        pass
    ids = [f"{e['id']}#{f['name']}" for e in _entities(files) for f in e["facts"]]
    seen = [{"fact": i, "value": v, "source": "https://a.example/x", "collected": d} for i in ids[:4] for v, d in [("9:00 to 17:00", "2026-12-21"), ("new", "2026-12-22")][: 1 + len(i) % 2]]
    return {"files": files, "pages": pages, "day": DAY, "later": LATER, "lock": lock, "observations": seen}


def _entities(files):
    try:
        return markdown.model(files)["entities"]
    except ValueError:
        return []


def attempt(f):
    try:
        return f()
    except ValueError:
        return {"failed": True}


def ours(s):
    def run():
        m = markdown.model(s["files"], s["pages"])
        r = engine.compile(m, s["day"], s["lock"])
        p = engine.publish(r)
        done = attempt(lambda: engine.sync(m, s["day"], s["lock"]))
        return {
            "report": r, "sync": done, "publish": p, "plan": engine.plan(r, 20), "turns": engine.turns(r, 60), "copies": [{k: v for k, v in x.items() if k != "pattern"} for x in engine.copies(m, r)],
            "observe": attempt(lambda: engine.observe(r, s["observations"])), "later": engine.compile(m, s["later"], s["lock"]),
            "aged": engine.publish(engine.compile(m, s["later"], s["lock"]))["counts"], "gather": engine.gather([p, {**p, "scope": "other"}], "All", "all", s["day"])}
    return json.loads(json.dumps(attempt(run)))


def same(x):
    """Leave aside what only one side writes: undefined parents and the null or absent frequency of a type."""
    if isinstance(x, dict):
        return {k: same(v) for k, v in x.items() if not (k in ("types", "words"))}
    return [same(v) for v in x] if isinstance(x, list) else x


@pytest.mark.skipif(not shutil.which("node"), reason="Node is only needed for the web views")
def test_both_engines_agree():
    scenarios = [scenario(seed) for seed in range(300)]
    ran = subprocess.run(["node", ROOT / "tests/conformance.mjs"], input=json.dumps(scenarios), capture_output=True, text=True, check=True)
    theirs, kinds, states = json.loads(ran.stdout), {"with_errors": 0, "clean": 0}, set()
    for seed, (s, js) in enumerate(zip(scenarios, theirs, strict=True)):
        py = ours(s)
        kinds["with_errors" if py["report"]["errors"] else "clean"] += 1
        states |= {f["state"] for f in py["report"]["facts"]}
        for key in py:
            if key == "aged" and py["report"]["errors"]:
                continue
            assert same(py[key]) == same(js[key]), f"scenario {seed}, {key}"
    assert min(kinds.values()) > 80, kinds  # sound files as well as broken ones
    assert states == set(engine.STATES) - {"conflict"}  # only adapters report conflicts
