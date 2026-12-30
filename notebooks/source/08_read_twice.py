%% text
# 8. Read twice

Compare two fictional readings of a town notice. A difference flags a question for review. This exercise does not estimate model accuracy.
%%
import json
from pathlib import Path
from civic_ontology import audit, changes
def read(n):
    return audit(**json.loads(Path(f"../examples/captures/{n}.json").read_text()))
delta = changes(read(1), read(2))
assert len(delta["added"]) == len(delta["no_longer_observed"]) == 1
print(delta)
