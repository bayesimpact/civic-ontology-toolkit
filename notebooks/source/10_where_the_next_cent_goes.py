%% text
# 10. Where the next cent goes

Once a model is chosen, some budget is left. Should it read again, check itself, think longer, or work with another model? Here are the comparisons we ran in December 2026, including the ones that failed.
%%
import csv, random
from pathlib import Path
import matplotlib.pyplot as plt

rows = [{**r, **{k: float(r[k]) for k in ("difference", "low", "high")}} for r in csv.DictReader(Path("data/experiments-2026-12.csv").open(encoding="utf-8"))]

fig, ax = plt.subplots(figsize=(11, 5.4))
for y, r in enumerate(reversed(rows)):
    settled = r["low"] > 0 or r["high"] < 0
    color = "#1b1a18" if settled else "#a39b8c"
    ax.plot([r["low"], r["high"]], [y, y], color=color, lw=1.6)
    ax.scatter(r["difference"], y, s=46, color=color if settled else "white", edgecolor=color, zorder=3)
ax.axvline(0, color="#1b1a18", lw=.8, ls=":")
ax.set_yticks(range(len(rows)), [f"{r['experiment']}\n{r['unit']}, {r['size']}" for r in reversed(rows)], fontsize=8.5)
ax.set_xlabel("Difference in points, with its 95% margin"); ax.spines[["top", "right", "left"]].set_visible(False); ax.tick_params(axis="y", length=0)
fig.tight_layout(); plt.show()
%% text
Filled markers show intervals excluding zero. Figure 6 reports eleven exploratory comparisons without adjustment for multiple testing. The reference relies on model agreement. It cannot establish the accuracy of additional candidates.
