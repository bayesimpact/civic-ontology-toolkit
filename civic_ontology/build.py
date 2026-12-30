"""Build: what leaves the folder. Pages with their values, tables by theme, the published report and the web view."""
from html import escape
from pathlib import Path

from . import engine, markdown
from .hold import base

WEB = next((p for p in (Path(__file__).parent / "web", Path(__file__).parents[1] / "view") if p.is_dir()), None)


def cleared(report, sources):
    """Keep the quotes only when the publisher lets us show its text. A source that says nothing keeps its quotes private."""
    by = {s["url"]: s.get("reuse", "facts") for s in sources.values()}
    kept = [f for f in report["facts"] if by.get(f["source"]) != "none"]
    if len(kept) != len(report["facts"]):
        report = engine.publish({**report, "facts": [{**f, "internal": True} if by.get(f["source"]) == "none" else f for f in report["facts"]]})
    return {**report, "facts": [f if by.get(f["source"]) == "text" else {k: v for k, v in f.items() if k != "quote"} for f in report["facts"]]}


def applies(f, french):
    """The condition of a fact, then the days between which it applies."""
    start, end = ("à partir du", "jusqu’au") if french else ("from", "until")
    return ", ".join(filter(None, [f.get("condition"), f.get("starts") and f"{start} {f['starts']}", f.get("ends") and f"{end} {f['ends']}"]))


def tables(model, report):
    """The views declared in ONTOLOGY.md: the same facts, seen by theme. Each line keeps its condition, its source and its date."""
    names = {e["id"]: e["name"] for e in report["entities"]}
    french = str(model.get("language", "")).startswith("fr")
    heads = ["Sujet", "Valeur", "Condition", "Source", "Lu le", "Relu par une personne"] if french else ["Subject", "Value", "Condition", "Source", "Read on", "Checked by a person"]
    yes, no = ("oui", "non") if french else ("yes", "no")
    return {v["view"]: {"heads": heads, "rows": [[names.get(f["entity"], f["entity"]), f["value"], applies(f, french), f["source"], f["collected"], yes if f["checked"] else no]
                                                 for f in sorted(report["facts"], key=lambda f: (names.get(f["entity"], ""), f["name"])) if base(f["name"]) in v["shows"]]} for v in model["views"]}


def as_markdown(title, table):
    line = lambda cells: f"| {' | '.join(markdown.cell(c) for c in cells)} |"
    return "\n".join([f"# {title}", "", line(table["heads"]), "|" + "---|" * len(table["heads"]), *map(line, table["rows"])]) + "\n"


def page(report, language):
    """The web view, with a plain list for whoever has no script."""
    name = escape(report["name"])
    names = {e["id"]: e["name"] for e in report["entities"]}
    term = lambda n: report["words"].get(base(n), {}).get("label") or base(n).replace("_", " ")
    items = "".join(f"<li><strong>{escape(names.get(f['entity'], f['entity']))}</strong>, {escape(term(f['name']))} : {escape(f['value'])}{escape(' (' + when + ')') if (when := applies(f, language.startswith('fr'))) else ''}</li>" for f in report["facts"])
    return (f'<!doctype html>\n<html lang="{escape(language)}">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{name}</title>\n'
            '<link rel="stylesheet" href="civic/view.css">\n<style>body{font-family:system-ui,sans-serif;max-width:76rem;margin:2rem auto;padding:0 1.25rem}</style>\n'
            f'<script type="module" src="civic/view.mjs"></script>\n</head>\n<body>\n<h1>{name}</h1>\n<civic-ontology src="civic.json"></civic-ontology>\n<noscript><ul>{items}</ul></noscript>\n</body>\n</html>\n')


def prepared(folder, day=None, parents=(), drafts=False):
    """What may leave the folder: the model, the whole report, the public one, and a warning when drafts are in it."""
    model, whole = folder.model(), folder.report(day, parents)
    if whole["errors"]:
        raise ValueError("\n".join(whole["errors"]))
    report, notice = whole, ""
    if drafts:
        waiting = sum(bool(f.get("draft")) for f in whole["facts"])
        french = str(model.get("language", "")).startswith("fr")
        notice = f"Aperçu privé : {waiting} informations sur {len(whole['facts'])} n’ont été relues par personne." if french else f"Private preview: nobody has checked {waiting} of these {len(whole['facts'])} facts."
        report = {**whole, "notice": notice, "facts": [{k: v for k, v in f.items() if k != "draft"} for f in whole["facts"]]}
    return model, whole, cleared(engine.publish(report), folder.sources), notice


def build(folder, out, day=None, parents=(), drafts=False):
    """Write everything to `out`. With `drafts`, facts nobody has checked are included, for a private preview."""
    out = Path(out)
    if out.resolve() == folder.root.resolve():
        raise ValueError("The output folder must differ from the source folder")
    model, report, public, _ = prepared(folder, day, parents, drafts)
    language = model.get("language", "en")
    values = {f["id"]: f["value"] for f in public["facts"]}

    def write(name, text):
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")

    from .folder import dump
    from .hold import slug
    for p in model["pages"]:
        write(p["url"], markdown.render(p["text"], values.get))
    for title, table in tables(model, public).items():
        write(f"views/{slug(title)}.md", as_markdown(title, table))
    write("civic.json", dump(public))
    write("index.html", page(public, language))
    for f in ("engine.mjs", "markdown.mjs", "view.mjs", "view.css"):
        write(f"civic/{f}", (WEB / f).read_text("utf-8"))
    return {"pages": len(model["pages"]), "views": len(model["views"]), "facts": len(public["facts"]), "held_back": len(report["facts"]) - len(public["facts"])}
