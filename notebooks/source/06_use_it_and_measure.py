%% text
# 6. Build a public view

Explore the public files for an invented town. Check that the generated report excludes drafts.
%%
from civic_ontology.build import build
from civic_ontology.folder import Folder
import json, tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    print(build(Folder("../examples/valombre"), tmp, "2026-12-20"))
    facts = json.loads((Path(tmp) / "civic.json").read_text())["facts"]
    assert facts and all(not row.get("draft") for row in facts)
