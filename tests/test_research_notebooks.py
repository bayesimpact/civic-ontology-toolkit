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


def test_bilingual_benchmarks_use_the_published_panels_and_recall():
    with (ROOT / "notebooks/data/experiments-2026-12.csv").open(encoding="utf-8") as data:
        second_read = next(csv.DictReader(data))
    assert second_read["size"] == "500 pages"
    for lang, file in (("fr", "README.fr.md"), ("en", "README.md")):
        text = (ROOT / file).read_text("utf-8")
        for figure in (4, 5):
            assert f"(docs/images/pareto-{figure}-{lang}.png)" in text
        for key in ("difference", "low", "high"):
            value = second_read[key]
            assert (value.replace(".", ",") if lang == "fr" else value) in text


def test_published_labels_match_both_charts():
    render = runpy.run_path(str(ROOT / "docs/images/yield_chart.py"))["render"]
    for lang in ("fr", "en"):
        assert render(lang) == (ROOT / f"docs/images/labels-{lang}.svg").read_text("utf-8")
