%% text
# 4. Extract, check and review

In a fictional town, compare a claim with the source. Try changing the time in the quotation. A matching quotation still needs human review for scope and conditions.
%%
from civic_ontology import audit, counts
from pathlib import Path
import json
sample = json.loads(Path("../examples/captures/1.json").read_text())
print(sample["source"]["text"], counts(audit(**sample)))
sample["batch"]["claims"][0]["quote"] = "Town hall opens at 19:00 on Saturdays."
assert counts(audit(**sample))["claim"] == 0
