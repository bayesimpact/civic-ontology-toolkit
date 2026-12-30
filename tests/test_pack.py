from pathlib import Path
from civic_ontology.collect import digest
from civic_ontology.folder import Folder

def test_published_guides():
    root = Path(__file__).parents[1] / "packs/demarches-fr"
    folder = Folder(root)
    assert len(folder.captures) == 12
    assert folder.sources.keys() == folder.captures.keys()
    for key, c in folder.captures.items():
        assert folder.sources[key]["reuse"] == "text"
        assert c["url"] == folder.sources[key]["url"]
        assert c["sha256"] == digest(c["text"])
        assert c["captured_at"].startswith("2026-12-30")
    assert not any((root / name).exists() for name in ("claims", "recordings", "facts", "questions.tsv"))
