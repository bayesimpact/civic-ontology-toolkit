"""The research notebooks: their data, their figures and what the README says about them."""
from pathlib import Path
import csv
import json
import re
import runpy

ROOT = Path(__file__).parents[1]


def test_the_invented_country_is_what_its_script_writes():
    home = ROOT / "examples/invented-country"
    kept = [json.loads(line) for line in (home / "pages.jsonl").read_text("utf-8").splitlines()]
    assert kept == runpy.run_path(str(home / "make.py"))["pages"]()
    assert all(page["site"].endswith(".example") for page in kept)


def test_the_readme_counts_the_settled_experiments():
    rows = list(csv.DictReader((ROOT / "notebooks/data/experiments-2026-12.csv").open(encoding="utf-8")))
    settled = [r for r in rows if float(r["low"]) > 0 or float(r["high"]) < 0]
    assert (len(rows), len(settled)) == (11, 6)
    assert all(float(r["low"]) <= float(r["difference"]) <= float(r["high"]) for r in rows)


def test_every_local_link_and_figure_of_the_front_pages_exists():
    for name in ("README.md", "README.fr.md", "DATA.md", "docs/PIPELINE.md", "examples/invented-country/README.md"):
        page = ROOT / name
        for link in re.findall(r"\]\((?!http|#)([^)#]+)", page.read_text("utf-8")):
            assert (page.parent / link).exists(), f"{name}: {link}"
