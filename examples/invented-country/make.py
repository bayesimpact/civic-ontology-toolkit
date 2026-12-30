"""Write pages.jsonl: 60 invented town sites, with the errors we planted. No real town, page or person. CC0 1.0.

    python examples/invented-country/make.py

Three situations look alike in a crawl, and only the first is an error:
  old      the law changed from 3 to 5 days, and the page kept 3
  local    each town sets its own price, so different numbers are all right
  case     a national rule has an exception, and the page says which case it speaks of
"""
from pathlib import Path
import json
import random

HERE = Path(__file__).parent
LAW = {"rule": "birth", "before": "3", "now": "5", "since": "2016-11-20", "source": "Law of the invented country, article 55"}


def pages(seed=7):
    rng, out = random.Random(seed), []
    for i in range(60):
        site, add = f"town-{i:02}.example", lambda kind, text: out.append({"site": site, "url": f"https://{site}/{kind}", "text": text, "planted": planted})
        old = rng.random() < 0.55  # the wrong value is the more common one, on purpose
        planted = "old" if old else "right"
        add("birth", f"A birth must be declared within {3 if old else 5} days at the town hall of the place of birth.")
        planted = "local"
        add("library", f"A library card costs {rng.choice([5, 8, 10, 12])} euros a year.")
        planted = "case"
        add("passport", f"A passport costs {rng.choice([86, 96])} euros." if rng.random() < 0.2 else f"A passport costs {rng.choice(['86 euros for an adult', '42 euros for a teenager', '17 euros for a child'])}.")
        if rng.random() < 0.3:
            planted = "right"
            add("news", f"The town council met {rng.randint(2, 9)} times this year.")
    return out


if __name__ == "__main__":
    (HERE / "pages.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pages()), "utf-8")
    (HERE / "law.json").write_text(json.dumps(LAW, indent=1) + "\n", "utf-8")
