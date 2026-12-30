import csv
from pathlib import Path


def test_published_blocks():
    path = Path(__file__).parents[1] / "notebooks/data/labels.csv"
    with path.open() as f:
        rows = list(csv.DictReader(f))
    assert [int(r["new_labels"]) for r in rows] == [73190, 67904, 64898, 62932]
    assert [int(r["pages_to"]) for r in rows] == [10000, 20000, 30000, 40000]
