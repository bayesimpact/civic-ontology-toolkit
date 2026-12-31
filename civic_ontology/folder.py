"""One ontology on disk. Everything is a text file, so Git keeps the history and anything can read it."""
from datetime import date
import json
from pathlib import Path

from . import engine, markdown


def today():
    return date.today().isoformat()


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def vocabulary_of(model):
    """The part of ONTOLOGY.md that an extraction must respect."""
    return {"version": model.get("version", "1"), "types": {k: t["meaning"] for k, t in model["types"].items()},
            "relations": {k: x["meaning"] for k, x in [*model["properties"].items(), *model["relations"].items()]}}


class Folder:
    def __init__(self, root):
        self.root = Path(root)

    def __repr__(self):
        return f"Folder({str(self.root)!r})"

    def path(self, name):
        """A path inside the folder. Names come from sources and models, so they never lead outside."""
        path = (self.root / name).resolve()
        if not path.is_relative_to(self.root.resolve()):
            raise ValueError(f"Outside the folder: {name}")
        return path

    def read(self, name, default=None):
        path = self.path(name)
        return json.loads(path.read_text("utf-8")) if path.exists() else default

    def write(self, name, content):
        path = self.path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content if isinstance(content, str) else dump(content), "utf-8")
        return path

    def texts(self, folder):
        return {p.relative_to(self.root).as_posix(): p.read_text("utf-8") for p in sorted((self.root / folder).rglob("*.md")) if not p.name.startswith(".")}

    def model(self):
        path = self.root / "ONTOLOGY.md"
        if not path.exists():
            raise ValueError(f"{self.root} has no ONTOLOGY.md. See SPEC.md.")
        return markdown.model({"ONTOLOGY.md": path.read_text("utf-8"), **self.texts("facts")}, self.texts("pages"))

    @property
    def lock(self):
        return self.read("civic.lock.json", {"facts": {}})

    def report(self, day=None, parents=()):
        return engine.compile(self.model(), day or today(), self.lock, parents)

    def sync(self, day=None, parents=()):
        done = engine.sync(self.model(), day or today(), self.lock, parents)
        self.write("civic.lock.json", done["lock"])
        return done

    def change(self, fact, patch):
        """Change the row of one fact in its file."""
        entity, name = fact.split("#")
        held = next((e for e in self.model()["entities"] if e["id"] == entity), None)
        if not held:
            raise ValueError(f"{fact} is not held here")
        self.write(held["path"], markdown.edit(self.path(held["path"]).read_text("utf-8"), name, patch))

    def confirm(self, facts, day=None):
        """Someone checked these facts. A pending proposal is set aside."""
        lock = self.lock
        for fact in facts:
            self.change(fact, {"checked": day or today()} | ({"status": ""} if self._drafted(fact) else {}))
            if fact in lock["facts"]:
                lock["facts"][fact].pop("proposed", None)
                lock["facts"][fact]["checked"] = ""  # a check made the same day as the last one still counts
        self.write("civic.lock.json", lock)
        return self.sync(day)

    def _drafted(self, fact):
        entity, name = fact.split("#")
        return any(f["name"] == name and f.get("status") == "draft" for e in self.model()["entities"] if e["id"] == entity for f in e["facts"])

    def observe(self, observations, accept=lambda fact, seen: False, day=None):
        """Take in a new collection: same values get a new date, others wait next to the current one."""
        first = self.sync(day)
        seen, lock = engine.observe(first["report"], observations, accept), first["lock"]
        for e in seen["edits"]:
            self.change(e["fact"], e["patch"])
            lock["facts"][e["fact"]].pop("proposed", None)
        for fact, proposal in seen["proposed"].items():
            lock["facts"][fact]["proposed"] = proposal
        self.write("civic.lock.json", lock)
        return {**seen, "sync": self.sync(day)}

    @property
    def sources(self):
        return {s["id"]: s for s in self.read("sources.json", {"sources": []})["sources"]}

    def capture_paths(self):
        return sorted([*(self.root / "captures").glob("*.json"), *(self.root / "local/captures").glob("*.json")], key=lambda p: p.name)

    def iter_captures(self, ids=()):
        """Index paths rather than retaining every document in memory."""
        wanted, index = set(ids), {}
        for path in self.capture_paths():
            record = json.loads(path.read_text("utf-8"))
            if not wanted or record["id"] in wanted:
                index[record["id"]] = path
        unknown = wanted - index.keys()
        if unknown:
            raise ValueError(f"No capture named {', '.join(sorted(unknown))}")
        for key, path in index.items():
            record = json.loads(path.read_text("utf-8"))
            if record["id"] != key:
                raise ValueError("Capture changed during extraction")
            yield key, record

    @property
    def captures(self):
        return {c["id"]: c for c in (json.loads(p.read_text("utf-8")) for p in self.capture_paths())}

    @property
    def claims(self):
        return {c["source"]["id"]: c for c in (json.loads(p.read_text("utf-8")) for p in sorted((self.root / "claims").glob("*.json")))}

    @property
    def reviews(self):
        path = self.root / "reviews.jsonl"
        return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()] if path.exists() else []

    @property
    def vocabulary(self):
        return vocabulary_of(self.model())
