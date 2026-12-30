"""History: when a value changed, and what was said about it. Git already knows, this only asks."""
import subprocess

from . import markdown


def history(folder, fact):
    """Every value a fact has had, the newest first, with the commit that brought it."""
    entity, name = fact.split("#")
    path = next((e["path"] for e in folder.model()["entities"] if e["id"] == entity), None)
    if not path:
        raise ValueError(f"{fact} is not held here")

    def git(*args):
        ran = subprocess.run(["git", "-C", str(folder.root), *args], capture_output=True, text=True)
        if ran.returncode:
            raise ValueError(f"Git has no history here: {ran.stderr.strip()[:200]}")
        return ran.stdout
    out = []
    for line in reversed(git("log", "--format=%H%x09%as%x09%s", "--", path).splitlines()):
        commit, day, why = line.split("\t", 2)
        try:
            rows = markdown.read(git("show", f"{commit}:./{path}"))["tables"].get("facts", [])
        except ValueError:
            continue
        row = next((r for r in rows if r["name"] == name), None)
        value = row["value"] if row else ""
        if not out or out[-1]["value"] != value:
            out.append({"value": value, "source": (row or {}).get("source", ""), "day": day, "commit": commit[:10], "why": why})
    return out[::-1]
