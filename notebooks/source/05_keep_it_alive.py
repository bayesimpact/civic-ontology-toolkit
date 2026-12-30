%% text
# 5. Keep it alive

A town changes its opening hours. Which other facts need review?
%%
from civic_ontology.folder import Folder
from pathlib import Path
import tempfile, shutil
with tempfile.TemporaryDirectory() as tmp:
    town = Folder(shutil.copytree("../examples/valombre", Path(tmp) / "town"))
    town.sync("2026-12-20")
    town.change("place/town-hall#hours", {"value": "9:00 to 16:00", "checked": "2026-12-20"})
    print(town.sync("2026-12-20")["impact"])
