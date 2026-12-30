"""Lit l'export officiel des fiches de Service Public et en fait des captures.

    uv run packs/demarches-fr/dila.py vosdroits-latest.zip --date 2026-12-30T17:29:36+00:00

L'export se télécharge à https://lecomarquage.service-public.gouv.fr/vdd/3.5/part/zip/vosdroits-latest.zip
Source : Service-Public.gouv.fr / DILA, Licence Ouverte 2.0. Le script ne télécharge rien.
"""
import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile

from civic_ontology.collect import capture, save
from civic_ontology.folder import Folder

PACK = Path(__file__).resolve().parent
DC = "{http://purl.org/dc/elements/1.1/}"
SKIP = {"FilDAriane", "SurTitre", "Audience", "Canal", "Theme", "SousThemePere", "DossierPere", "Reference", "VoirAussi",
        "PourEnSavoirPlus", "QuestionReponse", "Questionnaire", "RessourceWeb", "PivotLocal", "Condition", "TitreRiche", "Dossier", "QuiPeutMAider"}
CASES = {"Cas", "Situation", "Choix"}
NOTES = {"ASavoir", "ANoter", "Attention", "Exemple", "Rappel"}


def flat(node):
    return " ".join("".join(node.itertext()).split())


def title_of(node):
    found = node.find("Titre")
    return flat(found) if found is not None else ""


def lines(node, path=()):
    """Le texte de la fiche. Chaque cas garde son intitulé, car c'est lui qui dit à qui la règle s'applique."""
    for child in node:
        tag = child.tag
        if tag in SKIP or tag.startswith("{") or tag == "Titre":
            continue
        if tag in CASES and title_of(child):
            inner = (*path, title_of(child))
            yield f"\n[Cas : {' > '.join(inner)}]"
            yield from lines(child, inner)
        elif tag in ("Chapitre", "SousChapitre", "ServiceEnLigne", "OuSAdresser", "Definition", "Abreviation"):
            mark = {"Chapitre": "\n## ", "SousChapitre": "\n### ", "ServiceEnLigne": "- Service en ligne : ", "OuSAdresser": "- Où s'adresser : "}.get(tag, "\nDéfinition : ")
            yield mark + title_of(child)
            yield from lines(child, path)
        elif tag in NOTES:
            yield f"{title_of(child)} : " + " ".join(x.strip() for x in lines(child, path))
        elif tag == "Rangée":
            yield " | ".join(flat(c) for c in child if c.tag == "Cellule")
        elif tag == "Item":
            yield "- " + " ".join(x.strip() for x in lines(child, path))
        elif tag in ("Paragraphe", "Source"):
            if flat(child):
                yield flat(child)
        else:
            yield from lines(child, path)


def read(raw):
    """Une fiche XML donne son titre, son texte et sa date de mise à jour par l'éditeur."""
    root = ET.fromstring(raw)
    title = root.findtext(f"{DC}title")
    text = re.sub(r"\n{3,}", "\n\n", "\n".join([f"# {title}", *lines(root)])).strip()
    updated = re.search(r"\d{4}-\d\d-\d\d", root.findtext(f"{DC}date") or "")
    return title, text, updated[0] if updated else ""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("export", type=Path)
    parser.add_argument("--date", required=True, help="quand l'export a été téléchargé")
    parser.add_argument("--dossier", type=Path, default=PACK)
    options = parser.parse_args()
    folder = Folder(options.dossier)
    with zipfile.ZipFile(options.export) as archive:
        names = {Path(n).stem: n for n in archive.namelist() if n.endswith(".xml")}
        for id, source in folder.sources.items():
            if id not in names:
                print(id, "absente de l'export")
                continue
            title, text, updated = read(archive.read(names[id]))
            print(id, save(folder, capture(id, source["url"], text, "demarches-fr", options.date, title, updated)), title)


if __name__ == "__main__":
    main()
