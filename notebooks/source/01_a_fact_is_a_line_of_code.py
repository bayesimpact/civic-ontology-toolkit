%% text
# 1. A fact is a line of code

A town publishes its opening hours on four pages. They change. Three pages are updated.

Developers solved this problem long ago: write a value once, refer to it everywhere, keep the history, run checks before publishing. This notebook does the same with public information. No model is needed here.
%%
from pathlib import Path
import shutil, subprocess, tempfile
from civic_ontology.folder import Folder

root = Path(tempfile.mkdtemp()) / "valombre"
shutil.copytree("../examples/valombre", root)
town = Folder(root)
print((root / "facts/town-hall.md").read_text())
%% text
Each fact has a value, a source, a reading date and what it depends on. A page never repeats the value. It cites it.
%%
print((root / "pages/passport.md").read_text())
%%
from civic_ontology.engine import count

DAY = "2026-12-20"
report = town.sync(DAY)["report"]
{f["id"]: (f["value"], f["state"]) for f in report["facts"]}
%% text
## A value changes

The town hall now closes earlier. We change one line. The tool says what follows by itself and what a person must look at.
%%
town.change("place/town-hall#hours", {"value": "9:00 to 16:00", "checked": DAY})
done = town.sync(DAY)
done["changed"], done["impact"]
%% text
The page is rebuilt with the new value. The last ticket is **not** changed: it depends on the hours, but only the registry knows whether 16:30 still holds. The tool marks it and waits.
%%
{f["id"]: f["state"] for f in town.report(DAY)["facts"] if f["state"] != "current"}
%% text
## The history is Git

Nothing else is needed to know when a value changed and why.
%%
from civic_ontology.history import history

def git(*args):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=Registry", "-c", "user.email=registry@valombre.example", "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)

git("init", "-q"); git("add", "."); git("commit", "-qm", "Winter hours, council of 18 December")
town.change("place/town-hall#hours", {"value": "8:30 to 17:00"})
git("commit", "-qam", "Summer hours from 1 April")
[(x["value"], x["why"]) for x in history(town, "place/town-hall#hours")]
%% text
## What this gives

| Software | Public information |
|---|---|
| A constant | A fact, written once |
| A reference to it | `{{place/town-hall#hours}}` in a page |
| A dependency | `Depends on` |
| A failing test | A state other than `current` |
| `git blame` | Who changed the opening hours, when and why |

The next notebook gets the facts from existing pages.
