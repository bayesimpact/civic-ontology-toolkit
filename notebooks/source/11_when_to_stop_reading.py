%% text
# 11. When to stop reading

Figure 3b of the [working paper](https://www.bayesimpact.org/documents/civic-ontology-preprint.en.pdf) counts new labels across blocks of 10,000 French pages. A spelling variant may count as another label.
%%
from pathlib import Path
import csv
import matplotlib.pyplot as plt
rows = list(csv.DictReader(Path("data/labels.csv").read_text().splitlines()))
counts = [int(row["new_labels"]) for row in rows]
plt.figure(figsize=(7,4))
plt.bar(["1", "2", "3", "4"], counts)
plt.xlabel("Block of 10,000 pages")
plt.ylabel("New labels")
plt.show()
print(f"Decrease from first to fourth block: {1-counts[-1]/counts[0]:.0%}")
