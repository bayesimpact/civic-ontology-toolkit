"""RDF export: no condition lost, nothing unchecked let out, nothing made up, and the same graph in both formats."""
import json
from pathlib import Path
import re
import shutil

import pytest

from civic_ontology import rdf
from civic_ontology.folder import Folder

ROOT, DAY = Path(__file__).parents[1], "2026-12-30"
TOWN, PACK = ROOT / "examples/valombre-services", ROOT / "examples/valombre"
CV, DCT, CIVIC = rdf.PREFIXES["cv"], rdf.PREFIXES["dct"], rdf.PREFIXES["civic"]


def nodes(root, **options):
    g, counts = rdf.graph_of(Folder(root), DAY, **options)
    return g.subjects(), counts


def copy(tmp_path, root=TOWN):
    return Path(shutil.copytree(root, tmp_path / "town"))


def edit(path, old, new):
    text = path.read_text("utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), "utf-8")


def from_jsonld(text):
    """The triples of our own JSON-LD, read back by hand."""
    data, out = json.loads(text), set()
    spread = lambda k: data["@context"][k.split(":", 1)[0]] + k.split(":", 1)[1] if k.split(":", 1)[0] in data["@context"] else k
    for n in data["@graph"]:
        out |= {(n["@id"], rdf.TYPE, ("iri", t)) for t in n.get("@type", [])}
        for p, objects in n.items():
            if p[0] != "@":
                out |= {(n["@id"], spread(p), ("iri", o["@id"]) if "@id" in o else ("typed", o["@value"], o["@type"]) if "@type" in o else ("text", o["@value"], o.get("@language", ""))) for o in objects}
    return out


@pytest.mark.parametrize("root", [TOWN], ids=lambda p: p.name)
def test_every_fact_keeps_its_condition_source_and_dates(root):
    held, (graph, counts) = Folder(root).report(DAY)["facts"], nodes(root, drafts=True)
    start = f"urn:civic:{Folder(root).model()['scope']}:"
    assert counts["facts"] == len(held) and counts["held_back"] == 0
    for f in held:
        n = graph[start + f["id"]]
        one = lambda p: [o[1] for o in n.get(p, [])]
        assert one(rdf.PREFIXES["rdf"] + "value") == [f["value"]]
        assert one(CIVIC + "condition") == ([f["condition"]] if f.get("condition") else [])
        assert (one(CIVIC + "appliesFrom"), one(CIVIC + "appliesUntil")) == ([f["starts"]] if f.get("starts") else [], [f["ends"]] if f.get("ends") else [])
        assert one(DCT + "source") == [f["source"]] and one(CIVIC + "readOn") == [f["collected"]]
        assert one(CIVIC + "draft") == ["true" if f.get("draft") else "false"]


@pytest.mark.parametrize("root", [TOWN], ids=lambda p: p.name)
def test_the_european_view_repeats_the_condition(root):
    """A reader who only knows CPSV-AP must not take "in some cases" for "always"."""
    graph, _ = nodes(root, drafts=True)
    seen = 0
    for s, n in graph.items():
        for origin in n.get(rdf.PREFIXES["prov"] + "wasDerivedFrom", []):
            condition = graph[origin[1]].get(CIVIC + "condition")
            if s.endswith(tuple(f".cpsv{x}" for x in ("", "-2"))) and condition:
                assert any(condition[0][1] in o[1] for objects in n.values() for o in objects if o[0] == "text"), s
                seen += 1
    assert seen


def test_two_values_under_two_conditions_stay_two_costs_and_an_ended_one_is_no_cost():
    graph, _ = nodes(TOWN)
    costs = graph["urn:civic:valombre-services:procedure/parking-permit"][CV + "hasCost"]
    assert [graph[c[1]][DCT + "description"][0][1] for c in costs] == ["€45 a year (second car, from 2026-01-01)", "€20 a year (one car, from 2026-01-01)"]
    assert graph["urn:civic:valombre-services:procedure/parking-permit#fee-3"][CIVIC + "state"] == [("text", "ended", "")]


def test_a_conditional_relation_never_becomes_a_bare_link(tmp_path):
    root = copy(tmp_path)
    here = root / "facts/address-change.md"
    link = ("urn:civic:valombre-services:procedure/parking-permit", DCT + "requires", ("iri", "urn:civic:valombre-services:procedure/address-change"))
    assert link in rdf.graph_of(Folder(root), DAY)[0].triples
    edit(here, "\n## Relations", "| before | parking permit | only for a new resident | First tell us that you moved. | 2026-12-01 | 2026-12-02 |\n\n## Relations")
    g = rdf.graph_of(Folder(root), DAY)[0]
    assert link not in g.triples
    assert not any(p.endswith("relation/before") for _, p, _ in g.triples)
    assert g.subjects()["urn:civic:valombre-services:procedure/address-change#before"][CIVIC + "condition"][0][1] == "only for a new resident"


def test_quotes_are_withheld_when_the_source_does_not_allow_them():
    graph, _ = nodes(TOWN)
    assert CIVIC + "quote" in graph["urn:civic:valombre-services:procedure/parking-permit#purpose"]
    assert CIVIC + "quote" not in graph["urn:civic:valombre-services:desk/front-desk#opening"]
    assert "Open Monday to Friday" not in rdf.turtle(rdf.graph_of(Folder(TOWN), DAY)[0])


def test_the_mapping_covers_every_word_and_no_other(tmp_path):
    root = copy(tmp_path)
    held = Folder(root).read("cpsv-ap.json")
    without = {k: v for k, v in held["none"]["terms"].items() if k != "tip"}
    for terms, message in (({**without, "advice": "x"}, "that ONTOLOGY.md does not have: advice"), (without, "says nothing about: tip")):
        Folder(root).write("cpsv-ap.json", {**held, "none": {**held["none"], "terms": terms}})
        with pytest.raises(ValueError, match=message):
            rdf.graph_of(Folder(root), DAY)
    (root / "cpsv-ap.json").unlink()
    assert not any("purl.org/vocab/cpsv" in str(t) or "m8g" in str(t) for t in rdf.graph_of(Folder(root), DAY)[0].triples)


def test_people_are_left_out_of_the_vocabulary_too(tmp_path):
    root = copy(tmp_path)
    edit(root / "ONTOLOGY.md", "| Type | Meaning |\n|---|---|", "| Type | Meaning | Personal |\n|---|---|---|")
    text = re.sub(r"^(\| (?:procedure|office|area|act|online_service) \|.*\|)$", r"\1 |", (root / "ONTOLOGY.md").read_text("utf-8").split("## Properties")[0], flags=re.M)
    text = re.sub(r"^(\| desk \|.*\|)$", r"\1 yes |", text, flags=re.M)
    (root / "ONTOLOGY.md").write_text(text + "## Properties" + (TOWN / "ONTOLOGY.md").read_text("utf-8").split("## Properties")[1], "utf-8")
    assert "front-desk" not in rdf.turtle(rdf.graph_of(Folder(root), DAY)[0])
    assert "type/desk" not in rdf.turtle(rdf.graph_of(Folder(root), DAY)[0])


def test_text_and_addresses_are_escaped():
    g = rdf.Graph()
    g.text("urn:x:a", "rdfs:label", 'He said "no"\\\n\ttab\x07', "en")
    g.link("urn:x:a", "dct:source", rdf.safe("https://town.example/a b?q=<é>&r=100%&s=%20"))
    text = rdf.turtle(g)
    assert r'"He said \"no\"\\\n\ttab\u0007"@en' in text
    assert "<https://town.example/a%20b?q=%3Cé%3E&r=100%25&s=%20>" in text
    assert from_jsonld(rdf.jsonld(g)) == set(g.triples)


@pytest.mark.parametrize("root", [TOWN, PACK], ids=lambda p: p.name)
def test_both_files_hold_the_same_graph_and_never_move(root, tmp_path):
    g, _ = rdf.graph_of(Folder(root), DAY, drafts=True)
    assert from_jsonld(rdf.jsonld(g)) == set(g.triples)
    for out in ("a", "b"):
        rdf.export(Folder(root), tmp_path / out, DAY, drafts=True)
    for name in ("civic.ttl", "civic.jsonld"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_the_output_folder_is_never_the_source():
    with pytest.raises(ValueError, match="must differ"):
        rdf.export(Folder(TOWN), TOWN, DAY)


def test_draft_relation_must_not_reappear_as_an_unconditional_link(tmp_path):
    root = copy(tmp_path)
    page = root / "facts/address-change.md"
    edit(page, "Checked |", "Checked | Status |")
    edit(page, "|---|---|---|---|---|---|", "|---|---|---|---|---|---|---|")
    edit(page, "2026-12-02 |", "2026-12-02 | |\n| before | parking permit | | First move. | 2026-12-01 | | draft |")
    public, counts = nodes(root)
    assert counts["held_back"] == 1
    assert DCT + "requires" not in public["urn:civic:valombre-services:procedure/parking-permit"]
    private, _ = nodes(root, drafts=True)
    assert CIVIC + "notice" in private["urn:civic:valombre-services:ontology"]
    assert private["urn:civic:valombre-services:procedure/address-change#before"][CIVIC + "draft"][0][1] == "true"


def test_reuse_and_source_metadata(tmp_path):
    root = copy(tmp_path)
    edit(root / "sources.json", '"address", "url": "https://valombre.example/address", "reuse": "text"',
         '"address", "url": "https://valombre.example/address", "reuse": "none"')
    graph, _ = nodes(root, drafts=True)
    assert "urn:civic:valombre-services:procedure/address-change" not in graph
    source = graph["https://valombre.example/parking"]
    assert source[DCT + "creator"][0][1] == "Town of Valombre"
    assert source[DCT + "rights"][0][1] == "CC0 1.0"


@pytest.mark.parametrize("start", ["relative/", "https://town.example/a#fragment", "https://town.example/?q="])
def test_bad_base(start):
    with pytest.raises(ValueError, match="base"):
        rdf.graph_of(Folder(TOWN), DAY, start=start)


def test_cli(tmp_path, capsys):
    from civic_ontology.cli import main
    with pytest.raises(SystemExit) as result:
        main(["rdf", str(TOWN), str(tmp_path), "--day", DAY, "--base", "https://town.example/id/", "--json"])
    assert result.value.code == 0
    assert json.loads(capsys.readouterr().out)["services"] == 2
    assert "<https://town.example/id/ontology>" in (tmp_path / "civic.ttl").read_text()
