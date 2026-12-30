"""New labels per block of pages, working paper v0.4, figure 3b."""
import csv
from pathlib import Path

HERE = Path(__file__).parent


def render(language):
    french = language == "fr"
    with (HERE.parents[1] / "notebooks/data/labels.csv").open(encoding="utf-8") as file:
        blocks = list(csv.DictReader(file))
    title = "Nouveaux intitulés par tranche de 10 000 pages" if french else "New labels per 10,000 pages"
    def number(n):
        return f"{int(n):,}".replace(",", " " if french else ",")
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="370" viewBox="0 0 960 370" '
        'font-family="Helvetica,Arial,sans-serif" fill="#171612" role="img">',
        f'<title>{title}</title>',
        '<rect width="960" height="370" fill="#f3f0e9"/>',
        '<defs><pattern id="dots" width="8" height="8" patternUnits="userSpaceOnUse">'
        '<circle cx="4" cy="4" r="3" fill="#171612"/></pattern></defs>',
        f'<text x="32" y="52" font-family="Georgia,serif" font-size="32">{title}</text>',
    ]
    for i, block in enumerate(blocks):
        n = int(block["new_labels"])
        y = 88 + 58 * i
        width = 8 * round(n / 1000)
        first, last = number(block["pages_from"]), number(block["pages_to"])
        svg.extend([
            f'<text x="32" y="{y+24}" font-size="21">{first} – {last}</text>',
            f'<rect x="216" y="{y}" width="{width}" height="32" fill="url(#dots)"/>',
            f'<text x="{width+236}" y="{y+25}" font-size="24" font-weight="bold">{number(n)}</text>',
        ])
    key = "Un point ≈ 250 intitulés" if french else "One dot ≈ 250 labels"
    svg.append(f'<text x="32" y="342" font-size="18">{key}</text>')
    svg.append('<text x="924" y="342" text-anchor="end" font-size="18">Civic Ontology · v0.4 · Fig. 3b</text></svg>')
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    for lang in ("fr", "en"):
        (HERE / f"labels-{lang}.svg").write_text(render(lang), encoding="utf-8")
