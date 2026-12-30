"""Draw the published comparisons from figure 6."""
import csv
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).parent; ROOT = HERE.parent.parent
INK, GREY, BEIGE, TINT, GRID = "#000", "#555", "#DBC9A8", "#F2EFE9", "#e2e0db"
FR = {"Read the page again with the same model": "Relire la page avec le même modèle", "Check the first read, instead of reading again": "Vérifier la première lecture au lieu de relire",
      "Second read by another maker's model, instead of the same one": "Seconde lecture par le modèle d’un autre fabricant", "Maximum reasoning once, instead of two reads": "Effort maximal une fois au lieu de deux lectures",
      "Give the ontology while reading, instead of filing after": "Donner l’ontologie pendant la lecture, pas après", "Build from 500 pages, instead of 4,000": "Construire avec 500 pages au lieu de 4 000",
      "Merge ten drafts, instead of keeping one": "Fusionner dix brouillons au lieu d’en garder un", "Correct the ontology once": "Corriger l’ontologie une fois",
      "Correct it a second time": "La corriger une deuxième fois", "Correct it a third time": "La corriger une troisième fois",
      "One model to read and another to build, instead of one for both": "Un modèle pour lire et un autre pour construire",
      "points of facts found": "Accord modèle", "points of coverage": "Couverture", "points of agreement": "Accord"}
UNIT = {"points of facts found": "Model match", "points of coverage": "Coverage", "points of agreement": "Agreement"}


def text(x, y, s, size=12.5, fill=INK, weight=400, anchor="start"):
    return f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>'


def line(x1, y1, x2, y2, stroke=GRID, width=1, more=""):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{width}" {more}/>'


def save(name, w, h, body):
    (HERE / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="Inter,Helvetica Neue,Helvetica,Arial,sans-serif"><rect width="{w}" height="{h}" fill="#fff"/>{"".join(body)}</svg>\n', "utf-8")


def number(v, fr, digits=1, sign=False):
    s = f"{abs(v):,.{digits}f}"
    if fr: s = s.replace(",", "\u202f").replace(".", ",")
    return ("−" if v < 0 else "+" if sign and v > 0 else "") + s


def experiments(lang):
    fr = lang == "fr"; rows = list(csv.DictReader((ROOT / "notebooks/data/experiments-2026-12.csv").open(encoding="utf-8")))
    X = lambda v: 830 + v * 46
    top, step = 84, 40; end = top + step * len(rows)
    out = [text(24, 32, "Comparaison" if fr else "Comparison", 15, weight=700), text(X(0), 32, "Écart (points)" if fr else "Difference (points)", 15, weight=700, anchor="middle"),
           text(1256, 32, "Écart, IC à 95 %" if fr else "Difference, 95% CI", 12.5, weight=700, anchor="end")]
    for v in range(-8, 5, 2): out += [line(X(v), 66, X(v), end, INK if v == 0 else GRID, 1.2 if v == 0 else 1), text(X(v), 58, number(v, fr, 0, True), 12, GREY, anchor="middle")]
    for i, r in enumerate(rows):
        y = top + step * i + 14; d, lo, hi = (float(r[k]) for k in ("difference", "low", "high")); sure = lo > 0 or hi < 0
        name = FR[r["experiment"]] if fr else r["experiment"]; unit = FR[r["unit"]] if fr else UNIT[r["unit"]]
        size = r["size"].replace("ontology drafts", "brouillons d’ontologie").replace("facts", "faits") if fr else r["size"]
        if sure: out.insert(0, f'<rect x="12" y="{y - 19:.1f}" width="1256" height="36" rx="4" fill="{TINT}"/>')
        out += [text(24, y - 2, name, 13, weight=700 if sure else 400), text(24, y + 13, f"{unit}, {size}", 11, GREY),
                line(X(lo), y, X(hi), y, INK, 2 if sure else 1.4, "" if sure else 'stroke-dasharray="2 4"'),
                f'<circle cx="{X(d):.1f}" cy="{y}" r="6" fill="{INK if sure else "#fff"}" stroke="{INK if sure else GREY}" stroke-width="1.6"/>',
                text(1256, y + 4, f"{number(d, fr, 1, True)}  [{number(lo, fr)} ; {number(hi, fr)}]" if fr else f"{number(d, fr, 1, True)}  [{number(lo, fr)}, {number(hi, fr)}]", 12.5, INK if sure else GREY, 700 if sure else 400, "end")]
    y = end + 34
    out += [f'<circle cx="32" cy="{y - 4}" r="6" fill="{INK}"/>', text(46, y, "Écart établi à 95 %" if fr else "Gap significant at 95%", 12.5, GREY),
            f'<circle cx="222" cy="{y - 4}" r="6" fill="#fff" stroke="{GREY}" stroke-width="1.6"/>', text(236, y, "Écart non établi" if fr else "Gap not significant", 12.5, GREY)]
    save(f"experiments-{lang}.svg", 1280, y + 20, out)


for lang in ("en", "fr"):
    experiments(lang)
