"""Write and run the notebooks from the plain sources below, so that a change is easy to review.

    uv run notebooks/make.py            write and run them all
    uv run notebooks/make.py 02         only those whose name starts with 02

Cells are separated by a line that starts with %%. Text cells start with "%% text".
"""
from pathlib import Path
import sys

import nbformat
from nbconvert.preprocessors import ExecutePreprocessor

HERE = Path(__file__).resolve().parent


def cells(source):
    for block in source.split("\n%%")[1:]:
        kind, _, body = block.partition("\n")
        yield (nbformat.v4.new_markdown_cell if kind.strip() == "text" else nbformat.v4.new_code_cell)(body.strip())


def main():
    for path in sorted((HERE / "source").glob("*.py")):
        if len(sys.argv) > 1 and not path.name.startswith(sys.argv[1]):
            continue
        book = nbformat.v4.new_notebook(cells=list(cells("\n" + path.read_text("utf-8"))), metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}, "language_info": {"name": "python"}})
        ExecutePreprocessor(timeout=300).preprocess(book, {"metadata": {"path": str(HERE)}})
        for i, cell in enumerate(book.cells):
            cell["id"] = f"cell-{i}"
            cell.metadata.pop("execution", None)
        nbformat.write(book, HERE / f"{path.stem}.ipynb")
        print("written", path.stem)


if __name__ == "__main__":
    main()
