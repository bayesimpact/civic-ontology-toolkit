"""One fictional service, from a model response to a private RDF preview."""
from pathlib import Path
import shutil

import pytest

from civic_ontology import extract, hold, rdf
from civic_ontology.collect import capture
from civic_ontology.folder import Folder
from civic_ontology.watch import regenerate

SAMPLE = Path(__file__).parents[1] / "examples/valombre-services"
ROWS = [
    ("procedure", "Bike pass", "purpose", "Use the bike park", "Use the bike park with a Bike pass."),
    ("procedure", "Bike pass", "handled_by", "Town of Vale", "Town of Vale is responsible for the Bike pass."),
    ("office", "Town of Vale", "covers", "Vale", "Town of Vale has jurisdiction over Vale."),
    ("area", "Vale", "about", "A valley", "A valley called Vale."),
]


def town(root):
    for name in ("ONTOLOGY.md", "cpsv-ap.json"):
        shutil.copy(SAMPLE / name, root)
    f = Folder(root)
    page = capture("pass", "https://vale.example/bikes", "\n".join(row[-1] for row in ROWS),
                   "valombre-services", "2026-12-01T10:00:00Z")
    f.write("captures/pass.json", page)
    return f


def ask(question):
    assert question["Service mapping"]["fields"]["procedure"]["cv:hasCompetentAuthority"] == ["handled_by"]
    return [dict(subject_type=t, subject=s, relation=r, object=o, quote=q, conditions="") for t,s,r,o,q in ROWS]


ask.name = "fixture"


def test_service_chain(tmp_path):
    f = town(tmp_path)
    report = extract.extract(f, ask, cpsv=True)["pass"]
    assert report["cpsv"]["services"][0]["missing"] == []
    assert not report["publishable"]
    assert len(hold.hold(f, draft=True)["linked"]) == 2
    assert rdf.graph_of(f, "2026-12-30")[1]["services"] == 0
    graph, counts = rdf.graph_of(f, "2026-12-30", drafts=True)
    assert counts["services"] == 1
    assert any(p == rdf.full("cv:hasCompetentAuthority") for s,p,o in graph.triples)
    assert any(p == rdf.full("dct:spatial") for s,p,o in graph.triples)
    regenerate(f, ask, cpsv=True)
    assert f.claims["pass"] == report


def test_unproven_values_and_conditions(tmp_path):
    def bad(question):
        claims = ask(question)
        claims[0]["conditions"] = "under 18"
        claims[1]["object"] = "The ministry"
        return claims
    bad.name = "fixture"
    report = extract.extract(town(tmp_path), bad, cpsv=True)["pass"]
    assert len(report["rejected"]) == 2
    assert set(report["cpsv"]["services"][0]["missing"]) == {"dct:description", "cv:hasCompetentAuthority"}


def test_missing_mapping_stops_before_model_call(tmp_path):
    f = town(tmp_path)
    f.path("cpsv-ap.json").unlink()
    with pytest.raises(ValueError, match="PublicService"):
        extract.extract(f, lambda q: pytest.fail("unexpected call"), cpsv=True)


def test_contact_alone_is_not_responsibility(tmp_path):
    f = town(tmp_path)
    text = "Contact Town of Vale for a Bike pass."
    c = f.captures["pass"]
    f.write("captures/pass.json", capture("pass", c["url"], text, c["scope"], c["captured_at"]))

    def contact(question):
        return [dict(ask(question)[1], quote=text)]
    contact.name = "fixture"
    r = extract.extract(f, contact, cpsv=True)["pass"]
    assert not r["items"]
    assert "cv:hasCompetentAuthority" in r["cpsv"]["services"][0]["missing"]


def test_unresolved_territory_and_condition(tmp_path):
    def partial(question):
        return [dict(ask(question)[1], conditions="for the Bike pass")]
    partial.name = "fixture"
    r = extract.extract(town(tmp_path), partial, cpsv=True)["pass"]["cpsv"]["services"][0]
    assert r["conditional"]
    assert "dct:spatial" in r["missing"]


def test_stale_capture_stops_before_model_call(tmp_path):
    f = town(tmp_path)
    f.write("captures/pass.json", dict(f.captures["pass"], text="replacement"))
    with pytest.raises(ValueError, match="source_changed"):
        extract.extract(f, lambda q: pytest.fail("unexpected call"), cpsv=True)


def test_cli_replays_one_request_and_keeps_claims_private(tmp_path, capsys):
    import json
    from civic_ontology.cli import main
    from civic_ontology.models import recorded
    f = town(tmp_path)
    calls = []

    def fixture(question):
        calls.append(question)
        return ask(question)
    fixture.name = "fixture"
    extract.extract(f, recorded(tmp_path / "recordings", fixture), cpsv=True)
    for command in ("regenerate", "extract"):
        with pytest.raises(SystemExit) as result:
            main([command, str(tmp_path), "pass", "--cpsv", "--json"])
        assert result.value.code == 0
        data = json.loads(capsys.readouterr().out)
    assert len(calls) == 1
    assert data["pass"]["services"] == 1
    assert data["pass"]["gaps"] == 0
    assert not f.claims["pass"]["publishable"]
