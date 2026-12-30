"""The whole chain on a fictional town, with a fake model and no network."""
import json
from pathlib import Path
import shlex
import subprocess

import pytest

from civic_ontology import collect, evidence, extract, hold, induce, markdown, models, review, watch
from civic_ontology.build import build
from civic_ontology.coherence import coherence
from civic_ontology.folder import Folder
from civic_ontology.history import history
from civic_ontology.search import score

URL = "https://valombre.example/passport"
TEXT = """# Passport
Bring an identity photo and proof of address less than 6 months old.

[Case: adult]
The passport costs 86 €.

[Case: child under 15]
The passport costs 17 €.

The registry opens at 9 am. You cannot stay more than 30 hours (or 48 hours for a couple)."""
VOCABULARY = {
    "types": [{"name": "procedure", "meaning": "What a person asks for"}, {"name": "document", "meaning": "A paper to bring"}],
    "properties": [{"name": "costs", "meaning": "Price to pay", "on": ["procedure"], "values": "one"}, {"name": "limit", "meaning": "A maximum", "on": ["procedure"], "values": "one"}],
    "relations": [{"name": "requires", "meaning": "Paper to bring", "inverse": "is required by", "on": ["procedure"], "to": ["document"]}],
}


def claim(relation, object, quote, conditions="", subject="Passport", kind="procedure"):
    return {"relation": relation, "subject": subject, "subject_type": kind, "object": object, "conditions": conditions, "quote": quote}


CLAIMS = [
    claim("costs", "86 €", "The passport costs 86 €.", "adult"),
    claim("costs", "17 €", "The passport costs 17 €.", "child under 15"),
    claim("requires", "identity photo", "Bring an identity photo"),
    claim("limit", "48 hours", "You cannot stay more than 30 hours (or 48 hours for a couple)."),
    claim("costs", "99 €", "The passport costs 99 €."),
    claim("invented", "x", "Bring an identity photo"),
]


@pytest.fixture
def folder(tmp_path):
    f = Folder(tmp_path / "town")
    f.write("ONTOLOGY.md", induce.write(induce.checked(VOCABULARY), {"name": "Valombre", "scope": "valombre", "version": "1", "language": "en", "every": 30}))
    f.write("sources.json", {"sources": [{"id": "passport", "url": URL, "reuse": "text"}]})
    collect.save(f, collect.capture("passport", URL, TEXT, "valombre", "2026-01-10T08:00:00+00:00", "Passport"))
    return f


def fake(answer):
    ask = lambda request: json.loads(json.dumps(answer))
    ask.name = "fake"
    return ask


def held(folder):
    extract.extract(folder, fake(CLAIMS))
    for x in review.items(folder):
        review.decide(folder, x["key"], "accept", "registrar", "2026-01-12")
    hold.hold(folder)
    folder.sync("2026-01-12")
    return folder


def test_a_vocabulary_is_a_draft_and_a_wrong_one_is_refused(folder):
    model = folder.model()
    assert model["status"] == "draft" and model["properties"]["costs"] == {"label": "costs", "meaning": "Price to pay", "on": ["procedure"], "values": "one"}
    for wrong in ({**VOCABULARY, "types": []}, {**VOCABULARY, "properties": [{"name": "costs", "meaning": "x", "on": ["nowhere"], "values": "one"}]}, {**VOCABULARY, "relations": [{"name": "Has Space", "meaning": "x", "on": ["document"]}]}, []):
        with pytest.raises(ValueError):
            induce.checked(wrong)
    assert induce.compare(model, {**model, "types": {}})["types"]["removed"] == ["document", "procedure"]


def test_the_model_cannot_add_a_quote_or_a_relation(folder):
    report = extract.extract(folder, fake(CLAIMS))["passport"]
    assert [x["object"] for x in report["items"] if x["kind"] == "claim"].count("99 €") == 0
    assert sorted(r["reason"] for r in report["rejected"]) == ["quote_mismatch", "unknown_relation"]
    assert "Bring an identity photo" not in json.dumps(report)  # claim files hold positions, not the text


def test_quotes_tolerate_spaces_but_keep_the_words_of_the_page():
    assert extract.align("a  cost\nof 5\u00a0€", "cost of 5 €") == (3, "cost\nof 5\u00a0€")
    assert extract.align("l’acte", "l'acte") == (0, "l’acte") and extract.align("ab", "ac") is None and extract.align("ab", " ") is None


def test_nothing_is_a_fact_until_someone_accepts_it(folder, tmp_path):
    extract.extract(folder, fake(CLAIMS))
    assert hold.hold(folder)["added"] == [] and hold.hold(folder)["waiting"] == 4
    drafts = hold.hold(folder, draft=True)
    assert len(drafts["added"]) == 4 and hold.hold(folder, draft=True)["added"] == []
    assert build(folder, tmp_path / "out", "2026-01-12")["facts"] == 0 and build(folder, tmp_path / "out", "2026-01-12", drafts=True)["facts"] == 4
    adult = next(x for x in review.items(folder) if x["object"] == "86 €")
    review.decide(folder, adult["key"], "accept", "registrar", "2026-01-12")
    assert hold.hold(folder, draft=True)["confirmed"] == ["procedure/passport#costs"]
    assert build(folder, tmp_path / "out", "2026-01-12")["facts"] == 1


def test_a_fact_keeps_its_condition_its_proof_and_its_name(folder):
    facts = {f["id"]: f for f in held(folder).report("2026-01-12")["facts"]}
    adult, child = facts["procedure/passport#costs"], facts["procedure/passport#costs-2"]
    assert (adult["value"], adult["condition"], adult["quote"], adult["source"], adult["checked"]) == ("86 €", "adult", "The passport costs 86 €.", URL, "2026-01-12")
    assert (child["value"], child["condition"]) == ("17 €", "child under 15")


def test_a_correction_needs_a_reason_and_teaches_the_next_extraction(folder):
    extract.extract(folder, fake(CLAIMS))
    limit = next(x for x in review.items(folder) if x["relation"] == "limit")
    with pytest.raises(ValueError):
        review.decide(folder, limit["key"], "correct", "registrar", "2026-01-12", value="30 hours")
    review.decide(folder, limit["key"], "correct", "registrar", "2026-01-12", "48 hours is for a couple", conditions="couple")
    hold.hold(folder)
    assert folder.report("2026-01-12")["facts"][0]["condition"] == "couple"
    assert "48 hours is for a couple" in extract.request(folder.vocabulary, folder.captures["passport"], folder.reviews)["Past corrections by reviewers"]


def test_coherence_raises_the_questions_a_person_must_settle(folder):
    held(folder)
    folder.change("procedure/passport#costs-2", {"condition": "adult"})
    kinds = {d["kind"]: d for d in coherence(folder, "2026-01-12")}
    assert kinds["several_values_in_quote"]["note"] == "48 hours [no condition], also 30"
    assert kinds["two_values"]["facts"] == ["procedure/passport#costs", "procedure/passport#costs-2"]
    folder.change("procedure/passport#costs", {"value": "87 €"})
    assert "value_not_in_quote" in {d["kind"] for d in coherence(folder, "2026-01-12")}


def test_a_new_reading_renews_what_still_stands_and_flags_the_rest(folder):
    held(folder)
    assert collect.save(folder, collect.capture("passport", URL, TEXT.replace("17 €", "20 €"), "valombre", "2026-02-20T08:00:00+00:00")) == "changed"
    out = watch.refresh(folder, "2026-02-20")
    assert out["gone"] == ["procedure/passport#costs-2"] and len(out["renewed"]) == 3 and out["extract"] == ["passport"]
    facts = {f["id"]: f for f in folder.report("2026-02-20")["facts"]}
    assert (facts["procedure/passport#costs"]["collected"], facts["procedure/passport#costs"]["state"]) == ("2026-02-20", "current")
    assert (facts["procedure/passport#costs-2"]["value"], facts["procedure/passport#costs-2"]["state"]) == ("17 €", "differs")
    assert hold.hold(folder)["added"] == []  # claims read on the former page are not written any more
    folder.confirm(["procedure/passport#costs-2"], "2026-02-21")
    assert next(f for f in folder.report("2026-02-21")["facts"] if f["id"].endswith("costs-2"))["state"] == "current"


def test_regeneration_compares_and_writes_nothing(folder):
    held(folder)
    refused = next(x for x in review.items(folder) if x["relation"] == "requires")
    review.decide(folder, refused["key"], "reject", "registrar", "2026-01-13", "Not useful")
    before = {p: p.read_text() for p in folder.root.rglob("*") if p.is_file()}
    changed = [{**CLAIMS[0], "object": "about 86 €"}, {**CLAIMS[1], "conditions": "under 15"}, CLAIMS[2], claim("requires", "proof of address", "proof of address less than 6 months old"), CLAIMS[5]]
    out = watch.regenerate(folder, fake(changed))
    assert out["totals"] == {"same": 1, "reworded": 1, "changed": 1, "gone": 1, "added": 1, "rejected": 1}
    assert out["returned"] == [refused["key"]] and out["unknown_terms"] == {"invented": 1}
    assert {p: p.read_text() for p in folder.root.rglob("*") if p.is_file()} == before


def test_a_recording_replays_only_the_same_request(tmp_path):
    ask = models.recorded(tmp_path / "r", fake({"ok": 1}), name="some-model")
    assert ask({"instructions": "a"}) == {"ok": 1} and models.recorded(tmp_path / "r")({"instructions": "a"}) == {"ok": 1}
    with pytest.raises(ValueError, match="No recording"):
        models.recorded(tmp_path / "r")({"instructions": "b"})


def test_an_agent_answers_through_files(tmp_path):
    ask = models.model("agent:me", tmp_path)
    with pytest.raises(models.Pending) as wait:
        ask({"instructions": "hello"})
    question = Path(str(wait.value))
    assert "hello" in question.read_text()
    question.with_suffix(".json").write_text("```json\n[1]\n```")
    assert ask({"instructions": "hello"}) == [1] and ask.name == "me" and not list((tmp_path / "pending").iterdir())


def test_a_command_and_a_broken_answer():
    program = """import sys; print('Here it is: {"a": %d} done' % len(sys.stdin.read().split()))"""
    assert models.command(shlex.join(["python3", "-c", program]))({"instructions": "one two"}) == {"a": 2}
    for text in ("no json", "[1, 2"):
        with pytest.raises(ValueError):
            models.parse(text)
    with pytest.raises(ValueError, match="failed"):
        models.command("false")({"instructions": "x"})


def test_history_comes_from_git(folder):
    held(folder)
    run = lambda *a: subprocess.run(["git", "-C", str(folder.root), "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True)
    run("init", "-q"), run("add", "."), run("commit", "-qm", "First reading")
    folder.change("procedure/passport#costs", {"value": "90 €"})
    run("commit", "-qam", "Price raised by the 2026 decree")
    folder.change("procedure/passport#costs-2", {"value": "18 €"})
    run("commit", "-qam", "Another fact")
    assert [(x["value"], x["why"]) for x in history(folder, "procedure/passport#costs")] == [("90 €", "Price raised by the 2026 decree"), ("86 €", "First reading")]


def test_the_score_wants_the_right_value_not_the_right_passage(folder):
    held(folder)
    folder.write("questions.tsv", "page\tquestion\tanswer\npassport\tHow much for a child passport?\t17 €\npassport\tMaximum stay?\t30 hours\n")
    out = score(folder, "2026-01-12")
    assert out["total"] == 2 and out["questions"][0]["facts"] and out["questions"][1]["facts"] is None and out["questions"][1]["text"]


def test_paths_never_leave_the_folder(folder):
    with pytest.raises(ValueError):
        folder.path("../elsewhere.md")
    assert hold.slug("../../Étrange œuvre d'art") == "etrange-oeuvre-d-art"


def test_the_former_fingerprint_is_unchanged():
    assert evidence.freeze("1", {"a": "b"}) == evidence.fingerprint(["1", {"a": "b"}]) and evidence.freeze("1", {"a": "b"}, {"t": "x"}) != evidence.freeze("1", {"a": "b"})


def test_generated_files_are_read_back(folder):
    for path in held(folder).root.rglob("facts/**/*.md"):
        assert markdown.read(path.read_text())["tables"]["facts"]


@pytest.mark.parametrize("reuse", ["text", "facts", "none", None])
def test_export_boundary(folder, tmp_path, reuse):
    source = {"id": "passport", "url": URL}
    if reuse:
        source["reuse"] = reuse
    folder.write("sources.json", {"sources": [source]})
    capture = folder.captures["passport"]
    (folder.root / "captures/passport.json").unlink()
    collect.save(folder, capture)
    assert (folder.root / "local/captures/passport.json").exists() == (reuse != "text")
    held(folder)
    folder.write("recordings/example.json", {"private": "RAW_RECORDING"})
    out = tmp_path / "web"
    result = build(folder, out, "2026-01-12")
    assert result["facts"] == (0 if reuse == "none" else 4)
    for path in out.rglob("*"):
        if path.is_file():
            assert not {"recordings", "claims", "captures"}.intersection(path.relative_to(out).parts)
            content = path.read_text()
            assert "RAW_RECORDING" not in content
            if reuse != "text":
                assert "The passport costs 86" not in content
            if reuse == "none":
                assert "86 €" not in content


def test_a_page_cannot_embed_a_restricted_value(folder, tmp_path):
    held(folder)
    folder.write("sources.json", {"sources": [{"id": "passport", "url": URL, "reuse": "none"}]})
    folder.write("pages/info.md", "Fee {{procedure/passport#costs}}")
    with pytest.raises(ValueError, match="Unknown or empty fact"):
        build(folder, tmp_path / "site", "2026-01-12")
    assert not (tmp_path / "site/info.md").exists()
