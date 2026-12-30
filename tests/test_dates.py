"""A rule can be decided before it applies. The day we read a page and the day its rule starts are two different days."""
import pytest

from civic_ontology import engine, markdown
from civic_ontology.cli import main
from civic_ontology.coherence import coherence
from civic_ontology.evidence import announced
from civic_ontology.folder import Folder
from civic_ontology.serve import Server

HEAD = "---\ncivic_ontology: 1\nname: Valombre\nscope: valombre\nevery: 90\n---\n## Types\n| Type | Meaning |\n|---|---|\n| place | p |\n\n## Properties\n| Property | Meaning | On | Values |\n|---|---|---|---|\n| fee | f | place | one |\n| notice | n | place | one |\n"
POOL = """---\nid: place/pool\n---\n## Facts
| Fact | Value | Condition | Applies from | Applies until | Quote | Source | Collected |
|---|---|---|---|---|---|---|---|
| fee | 4 € | adult | | 2026-12-31 | Adults pay 4 € until 31 December 2026 | https://valombre.example/pool | 2026-12-10 |
| fee-2 | 5 € | adult | 2027-01-01 | | Adults pay 5 € from 1 January 2027 | https://valombre.example/pool | 2026-12-10 |
| notice | Bring {{place/pool#fee}} | | | | | | |
"""
PAGES = {"pages/pool.md": "# Pool\nA swim costs {{place/pool#fee}}."}


def report(day, pool=POOL):
    return engine.compile(markdown.model({"ONTOLOGY.md": HEAD, "facts/pool.md": pool}, PAGES), day)


def states(day, pool=POOL):
    return {f["name"]: f["state"] for f in report(day, pool)["facts"]}


def look(tmp_path, pool, day="2026-12-26"):
    (tmp_path / "facts").mkdir()
    (tmp_path / "pages").mkdir()
    (tmp_path / "pages/pool.md").write_text(PAGES["pages/pool.md"])
    (tmp_path / "ONTOLOGY.md").write_text(HEAD)
    (tmp_path / "facts/pool.md").write_text(pool)
    return {x["kind"] for x in coherence(Folder(tmp_path), day)}


def test_a_decided_rule_waits_for_its_day():
    assert states("2026-12-26") == {"fee": "current", "fee-2": "coming", "notice": "current"}


def test_the_old_value_ends_by_itself_and_the_new_one_is_read_again():
    assert states("2027-01-01") == {"fee": "ended", "fee-2": "due", "notice": "ended"}
    assert states("2027-01-01", POOL.replace("| https://valombre.example/pool | 2026-12-10 |\n| notice", "| https://valombre.example/pool | 2026-12-31 |\n| notice"))["fee-2"] == "current"


def test_it_is_read_again_on_the_eve():
    assert {f["name"]: f["next"] for f in report("2026-12-26")["facts"]}["fee-2"] == "2026-12-31"


def test_a_succession_is_not_a_contradiction(tmp_path):
    assert "two_values" not in look(tmp_path, POOL)


def test_two_values_on_the_same_day_are_one(tmp_path):
    assert "two_values" in look(tmp_path, POOL.replace("2027-01-01 |", "2026-12-15 |"))


def test_a_date_left_in_the_proof_is_reported(tmp_path):
    assert "date_not_held" in look(tmp_path, POOL.replace("| 2027-01-01 | |", "| | |"))


def test_a_page_that_still_shows_an_ended_value_is_reported(tmp_path):
    assert "ended_in_use" in look(tmp_path, POOL, "2027-01-01")


def test_nothing_is_reported_while_the_old_value_holds(tmp_path):
    assert not look(tmp_path, POOL, "2026-12-31") & {"ended_in_use", "date_not_held", "two_values"}


def test_the_command_and_the_assistant_give_the_calendar(tmp_path, capsys):
    look(tmp_path, POOL)
    with pytest.raises(SystemExit) as done:
        main(["turns", str(tmp_path), "--day", "2026-12-26", "--within", "30"])
    assert done.value.code == 0
    told = capsys.readouterr().out
    assert "2027-01-01" in told and "place/pool#fee-2" in told and "pages/pool.md" in told
    assert Server(Folder(tmp_path), "2026-12-26").todo(30)["turns"][0]["day"] == "2027-01-01"
    assert Server(Folder(tmp_path), "2026-12-26").read("place/pool#fee-2")["facts"][0]["applies_from"] == "2027-01-01"


def test_the_calendar_says_what_to_rebuild():
    assert engine.turns(report("2026-12-26"), 30) == [{"day": "2027-01-01", "starts": ["place/pool#fee-2"], "ends": ["place/pool#fee", "place/pool#notice"], "recomputed": [], "check": [], "pages": ["pages/pool.md"]}]
    assert engine.turns(report("2026-12-26"), 3) == []
    assert engine.turns(report("2027-02-01"))[0]["pages"] == ["pages/pool.md"]  # still cited, so still listed


def test_dates_in_words():
    assert announced("applicable à compter du 1er janvier 2027") == ["2027-01-01"]
    assert announced("Entre en vigueur le 1er mars 2027, jusqu’au 31/12/2028") == ["2027-03-01", "2028-12-31"]
    assert announced("Send the form before 15 January 2027") == []
    assert announced("Dossier à déposer au plus tard le 15 janvier 2027") == []


def test_a_wrong_date_is_an_error():
    assert "place/pool#fee-2: starts is not a date (2027-02-31)" in report("2026-12-26", POOL.replace("2027-01-01", "2027-02-31"))["errors"]
    assert "place/pool#fee-2 ends before it starts" in report("2026-12-26", POOL.replace("| 2027-01-01 | |", "| 2027-01-01 | 2026-12-31 |"))["errors"]
