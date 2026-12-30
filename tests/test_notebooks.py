"""Every notebook runs from start to end without a key, and matches its plain source."""
from pathlib import Path
import os
import sys

import pytest

HERE = Path(__file__).parents[1] / "notebooks"
nbformat = pytest.importorskip("nbformat")
os.environ["MPLBACKEND"] = "Agg"  # no window: a figure must never wait for someone to close it
sys.path.insert(0, str(HERE))
from make import cells  # noqa: E402


@pytest.mark.parametrize("path", sorted((HERE / "source").glob("*.py")), ids=lambda p: p.stem)
def test_it_runs(path, monkeypatch):
    monkeypatch.chdir(HERE)
    wanted = list(cells("\n" + path.read_text("utf-8")))
    written = nbformat.read(HERE / f"{path.stem}.ipynb", 4).cells
    assert [c.source for c in written] == [c.source for c in wanted], "Run notebooks/make.py"
    assert not [o for c in written if c.cell_type == "code" for o in c.outputs if o.output_type == "error"]
    space = {}
    for c in wanted:
        if c.cell_type == "code":
            exec(compile(c.source, path.name, "exec"), space)
