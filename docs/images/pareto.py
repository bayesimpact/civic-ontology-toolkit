"""Export figures 4 and 5 from the two published working papers with Poppler."""
from pathlib import Path
import subprocess
import sys


def export(directory):
    # Page 3, bounds in PDF points measured from the top left. The French
    # introduction takes more lines. Include the shared legend under panel d.
    for lang, limits in (("en", [(40, 335), (374, 679)]),
                         ("fr", [(100, 395), (446, 751)])):
        pdf = directory / f"civic-ontology-preprint.{lang}.pdf"
        for number, (top, bottom) in enumerate(limits, 4):
            output = Path(__file__).parent / f"pareto-{number}-{lang}"
            subprocess.run([
                "pdftocairo", "-png", "-singlefile", "-f", "3", "-l", "3",
                "-r", "360", "-x", "510", "-y", str(5 * top),
                "-W", "1960", "-H", str(5 * (bottom - top)), pdf, output
            ], check=True)


if __name__ == "__main__":
    export(Path(sys.argv[1]))
