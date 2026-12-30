%% text
# 7. Find a rule that changed

A law changes once. The pages that copied it change one by one, or never. How do you find the ones left behind when nobody keeps a list of the rules that changed?

This notebook runs the method on an [invented country](../examples/invented-country): 60 town sites with errors that we planted, so we know the right answers. Everything in it is free to reuse, under CC0 1.0. No real town is named here or anywhere in this repository.
%%
import json, re
from collections import Counter, defaultdict
from pathlib import Path
import matplotlib.pyplot as plt

home = Path("../examples/invented-country")
pages = [json.loads(line) for line in (home / "pages.jsonl").read_text("utf-8").splitlines()]
len(pages), pages[0]["text"]
%% text
## Hide the numbers, group the same words

The program knows no rule. It replaces each number with a sign, then looks for sentences that repeat across sites with different numbers.
%%
groups = defaultdict(list)
for page in pages:
    groups[re.sub(r"\d+", "#", page["text"])].append((re.findall(r"\d+", page["text"])[0], page))
seen = {words: Counter(n for n, _ in rows) for words, rows in groups.items() if len({n for n, _ in rows}) > 1}
for words, values in seen.items():
    print(words, dict(values))
%% text
Four groups come out. Only one holds an error. The others are a price that each town sets, an event count, and a sentence that forgets to say which case it speaks of.

## Say why the numbers differ

This is the step where a language model helps, with one question per group instead of one per page. Here the answers are written by hand, so that the notebook runs without a key.
%%
why = {"birth": "one national rule", "library": "each town decides", "news": "not a rule", "passport": "several cases"}
kind = lambda rows: rows[0][1]["url"].rsplit("/", 1)[1]
{words: why[kind(groups[words])] for words in seen}
%% text
## Let the law decide, never the majority

Counting pages would pick the wrong number.
%%
law = json.loads((home / "law.json").read_text("utf-8"))
birth = next(rows for rows in groups.values() if kind(rows) == "birth")
count = Counter(n for n, _ in birth)
fig, ax = plt.subplots(figsize=(6, 1.8))
bars = ax.barh([f"{law['before']} days, before {law['since'][:4]}", f"{law['now']} days, the law today"], [count[law["before"]], count[law["now"]]], color=["#c9b48c", "#1b1a18"])
ax.bar_label(bars, padding=4); ax.set_xlabel("Pages of the invented country"); ax.spines[["top", "right"]].set_visible(False)
print("The majority says", count.most_common(1)[0][0], "days. The law says", law["now"], "days.")
plt.show()
%% text
## Score it against what we planted
%%
found = {p["url"] for n, p in birth if n == law["before"]}
planted = {p["url"] for p in pages if p["planted"] == "old"}
naive = {p["url"] for words in seen for n, p in groups[words] if n != seen[words].most_common(1)[0][0]}
score = lambda alerts: {"alerts": len(alerts), "right": len(alerts & planted), "missed": len(planted - alerts)}
{"flag whoever differs from the majority": score(naive), "group, explain, then ask the law": score(found)}
%% text
## What this does not show

The invented country is easy: every page uses the same sentence. On real pages, the same rule is written in many ways, and this net misses most of them. It is a cheap way to start, and a full reading is still needed. A perfect score here says that the code works. It says nothing about real sites.
