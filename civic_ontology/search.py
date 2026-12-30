"""Search the facts, and measure whether structuring them helps to find the right proof."""
import csv
import re
import sqlite3
import unicodedata

STOP = set("""que quel quels quelle quelles dans pour une des les aux qui est sont par apres avant plus sur avec mon mes son ses
the what which how for and are does from with when who""".split())


def words(text):
    text = "".join(c for c in unicodedata.normalize("NFD", text.casefold()) if not unicodedata.combining(c))
    return sorted({w for w in re.findall(r"[^\W_]{2,}", text) if (len(w) > 2 or w.isdigit()) and w not in STOP})


class Index:
    """A small full-text index in memory. `rows` are (id, title, text) and nothing is written on disk."""

    def __init__(self, rows):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.execute("create virtual table t using fts5(title, body, id unindexed, tokenize='unicode61 remove_diacritics 2')")
        self.db.executemany("insert into t values (?, ?, ?)", [(title, body, id) for id, title, body in rows])

    def find(self, query, limit=5):
        asked = " OR ".join(f'"{w}"' for w in words(query))
        return [r[0] for r in self.db.execute("select id from t where t match ? order by rank, rowid limit ?", (asked, limit))] if asked else []


def of_facts(report):
    """Index the facts by what they say, their condition and their proof."""
    names = {e["id"]: e["name"] for e in report["entities"]}
    meaning = {k: v["meaning"] for k, v in report.get("words", {}).items()}
    return Index((f["id"], names.get(f["entity"], f["entity"]), " ".join([f["name"].replace("_", " "), meaning.get(re.sub(r"-\d+$", "", f["name"]), ""), f["value"], f.get("condition", ""), f.get("quote", "")])) for f in report["facts"])


def windows(text, size=440, step=320):
    return [text[i:i + size] for i in range(0, max(1, len(text) - (size - step)), step)]


def _holds(text, value):
    """The expected value is there, as a whole number and not as part of another."""
    flat = lambda s: " ".join(s.casefold().split())
    return bool(re.search(rf"(?<!\d){re.escape(flat(value))}(?!\w)", flat(text)))


def questions(folder):
    path = folder.root / "questions.tsv"
    return list(csv.DictReader(path.open(encoding="utf-8"), delimiter="\t")) if path.exists() else []


ARMS = ("text", "facts", "condition")


def score(folder, day=None, depth=5):
    """For each question, the rank of the first good answer, in the plain text and in the facts.

    text: a passage of the right page holds the value. facts: the value of the fact itself is right. A proof that also holds
    another number does not count, because the person would read the wrong one. condition: the answer is in the value or in the
    condition of the fact, as in "exempt" when "child under 18". It is a looser reading, so it is counted apart.
    """
    report, captures = folder.report(day), folder.captures
    by, pages = {f["id"]: f for f in report["facts"]}, {c["url"]: c["id"] for c in captures.values()}
    passages = {f"{c['id']}@{i}": w for c in captures.values() for i, w in enumerate(windows(c["text"]))}
    text = Index((k, captures[k.split("@")[0]]["title"], w) for k, w in passages.items())
    facts, out = of_facts(report), []
    rank = lambda good: good.index(True) + 1 if True in good else None
    for q in questions(folder):
        found = [by[k] for k in facts.find(q["question"], depth)]
        here = [pages.get(f["source"]) == q["page"] for f in found]
        out.append({**q, "text": rank([k.split("@")[0] == q["page"] and _holds(passages[k], q["answer"]) for k in text.find(q["question"], depth)]),
                    "facts": rank([h and _holds(f["value"], q["answer"]) for h, f in zip(here, found)]),
                    "condition": rank([h and (_holds(f["value"], q["answer"]) or _holds(f.get("condition", ""), q["answer"])) for h, f in zip(here, found)])})
    top = lambda n: {arm: sum(bool(r[arm]) and r[arm] <= n for r in out) for arm in ARMS}
    return {"questions": out, "first": top(1), "in_three": top(3), "in_five": top(5), "total": len(out)}
