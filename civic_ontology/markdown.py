"""Read and edit the Markdown files described in SPEC.md. Standard library only, no network."""
import re

FRENCH = {
    "name": "Fait", "value": "Valeur", "condition": "Condition", "quote": "Extrait", "source": "Source",
    "collected": "Collecté le", "checked": "Vérifié le", "every": "Tous les", "holder": "Tenu par",
    "starts": "Applicable du", "ends": "Applicable jusqu’au", "depends": "Dépend de", "visibility": "Visibilité", "status": "Statut", "relation": "Relation", "to": "Vers",
}
ENGLISH = {
    "name": "Fact", "value": "Value", "condition": "Condition", "quote": "Quote", "source": "Source",
    "collected": "Collected", "checked": "Checked", "every": "Every", "holder": "Holder",
    "starts": "Applies from", "ends": "Applies until", "depends": "Depends on", "visibility": "Visibility", "status": "Status", "relation": "Relation", "to": "To",
}
COLUMNS = {v.lower(): k for labels in (FRENCH, ENGLISH) for k, v in labels.items()}
COLUMNS |= {
    "applicable jusqu'au": "ends",
    "type": "type", "meaning": "meaning", "sens": "meaning", "inverse": "inverse", "personal": "personal",
    "personnel": "personal", "parent": "parent", "property": "property", "propriété": "property",
    "on": "on", "sur": "on", "values": "values", "valeurs": "values", "view": "view", "vue": "view",
    "shows": "shows", "montre": "shows", "label": "label", "libellé": "label",
}
SECTIONS = {
    "facts": "facts", "faits": "facts", "relations": "relations", "types": "types",
    "properties": "properties", "propriétés": "properties", "views": "views", "vues": "views",
}
REF = re.compile(r"\{\{\s*([\w./-]+#[\w.-]+)\s*\}\}")
YES = re.compile(r"(yes|oui)", re.I)


def cells(line):
    line = re.sub(r"(?<!\\)\|$", "", re.sub(r"^\|", "", line.strip()))
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]


def cell(value):
    return re.sub(r"\s*\n\s*", " ", str(value or "")).replace("|", "\\|")


def split(text):
    return [x.strip() for x in (text or "").split(",") if x.strip()]


def days(text):
    """"30", "30 days" or "never" gives 30, 30 or None."""
    if re.fullmatch(r"never|jamais|archive", text, re.I):
        return None
    found = re.fullmatch(r"(\d+)(?:\s*(?:days?|jours?|d|j))?", text, re.I)
    if not found or int(found[1]) < 1:
        raise ValueError(f"Unreadable frequency: {text}")
    return int(found[1])


def read(text):
    """A file: its header, its body, and its known tables with the line number of each row."""
    lines, head, tables, i = text.replace("\r\n", "\n").split("\n"), {}, {}, 0
    if lines[0] == "---":
        i = 1
        while i < len(lines) and lines[i] != "---":
            found = re.match(r"([\w-]+):\s*(.*)$", lines[i])
            if found:
                head[found[1]] = re.sub(r"^([\"'])(.*)\1$", r"\2", found[2]).strip()
            elif lines[i].strip() and not lines[i].startswith("#"):
                raise ValueError(f"Unreadable header line: {lines[i]}")
            i += 1
        if i == len(lines):
            raise ValueError("Header is not closed")
        i += 1
    start, section, columns = i, None, None
    while i < len(lines):
        title = re.match(r"#{1,6}\s+(.*)$", lines[i])
        if title:
            section, columns = SECTIONS.get(title[1].strip().lower()), None
        elif not section or not lines[i].strip().startswith("|"):
            columns = None
        elif columns is None:
            names = cells(lines[i])
            unknown = [n for n in names if n.lower() not in COLUMNS]
            if unknown:
                raise ValueError(f"Unknown column: {', '.join(unknown)}")
            columns = [COLUMNS[n.lower()] for n in names]
            if not re.fullmatch(r"[\s|:-]+", lines[i + 1] if i + 1 < len(lines) else ""):
                raise ValueError(f"Table without a separator under {section}")
            i += 1
        else:
            values = cells(lines[i])
            if len(values) != len(columns):
                raise ValueError(f"Line {i + 1}: {len(values)} cells for {len(columns)} columns")
            tables.setdefault(section, []).append({**dict(zip(columns, values)), "line": i, "columns": columns})
        i += 1
    return {"head": head, "tables": tables, "body": "\n".join(lines[start:])}


def _kept(**fields):
    """Only what is written. A missing frequency differs from "never", which is None."""
    return {k: v for k, v in fields.items() if v != ""}


def _every(text):
    return {"every": days(text)} if text else {}


def model(files, pages=None):
    """Markdown files, as a map of path to text, to the model the engine reads."""
    out = {"name": "", "scope": "", "types": {}, "properties": {}, "relations": {}, "views": [], "entities": [], "pages": []}
    for path, text in files.items():
        try:
            file = read(text)
            head, tables = file["head"], file["tables"]
            if head.get("civic_ontology"):
                out |= {"name": head.get("name", ""), "scope": head.get("scope", ""), "root": path} | _every(head.get("every"))
                out |= _kept(**{k: head.get(k, "") for k in ("url", "language", "version", "status", "reviewed")})
                for t in tables.get("types", []):
                    out["types"][t["type"]] = {"meaning": t.get("meaning", ""), "personal": bool(YES.fullmatch(t.get("personal", "")))} | _every(t.get("every")) | _kept(holder=t.get("holder", ""), parent=t.get("parent", ""))
                for p in tables.get("properties", []):
                    out["properties"][p["property"]] = {"meaning": p.get("meaning", ""), "on": split(p.get("on")), "values": p.get("values") or "many"} | _kept(label=p.get("label", ""))
                for r in tables.get("relations", []):
                    out["relations"][r["relation"]] = {"inverse": r.get("inverse", ""), "meaning": r.get("meaning", "")} | ({"on": split(r["on"])} if r.get("on") else {}) | _kept(label=r.get("label", ""))
                out["views"] += [{"view": v["view"], "shows": split(v["shows"])} for v in tables.get("views", [])]
            elif head.get("id"):
                out["entities"].append({
                    "id": head["id"], "type": head.get("type") or head["id"].split("/")[0], "name": head.get("name") or head["id"],
                    "draft": head.get("status") == "draft", "path": path,
                    **_every(head.get("every")), **_kept(**{k: head.get(k, "") for k in ("holder", "source", "visibility")}),
                    "facts": [{"name": r["name"], "value": r.get("value", ""), "depends": split(r.get("depends")), **_every(r.get("every")),
                               **_kept(**{k: r.get(k, "") for k in ("condition", "starts", "ends", "quote", "source", "collected", "checked", "holder", "visibility", "status")})}
                              for r in tables.get("facts", [])],
                    "relations": [{"word": r["relation"], "to": r["to"]} for r in tables.get("relations", [])],
                })
        except (ValueError, KeyError) as error:
            raise ValueError(f"{path}: {error}") from None
    for path, text in (pages or {}).items():
        title = re.search(r"^title:\s*(.+)$", text, re.M) or re.search(r"^#\s+(.+)$", text, re.M)
        out["pages"].append({"url": path, "title": title[1] if title else path, "text": text})
    return out


def _row(values):
    return f"| {' | '.join(cell(v) for v in values)} |"


def edit(text, name, patch):
    """Change cells of one fact and leave every other character as it was. A missing column is added."""
    row = next((r for r in read(text)["tables"].get("facts", []) if r["name"] == name), None)
    if not row:
        raise ValueError(f"No fact named {name}")
    lines, top, columns = text.replace("\r\n", "\n").split("\n"), row["line"], list(row["columns"])
    while lines[top - 1].strip().startswith("|"):
        top -= 1
    labels = FRENCH if cells(lines[top])[0].lower() == "fait" else ENGLISH
    for key in patch:
        if key in columns:
            continue
        if key not in labels:
            raise ValueError(f"Unknown column: {key}")
        columns.append(key)
        i = top
        while i < len(lines) and lines[i].strip().startswith("|"):
            lines[i] = _row([*cells(lines[i]), labels[key] if i == top else "---" if i == top + 1 else ""])
            i += 1
    now = cells(lines[row["line"]])
    lines[row["line"]] = _row([patch.get(c, now[k]) for k, c in enumerate(columns)])
    return "\n".join(lines)


def entity(head, facts, relations=(), language="en"):
    """A new entity file. Only the columns that hold something are written."""
    labels = FRENCH if language.startswith("fr") else ENGLISH
    used = [k for k in labels if k in ("name", "value") or any(f.get(k) for f in facts)]
    out = ["---", *(f"{k}: {v}" for k, v in head.items() if v), "---", "", f"# {head['name']}", "",
           "## Faits" if labels is FRENCH else "## Facts", "", _row(labels[k] for k in used), "|" + "---|" * len(used),
           *(_row(f.get(k, "") for k in used) for f in facts)]
    if relations:
        out += ["", "## Relations", "", _row([labels["relation"], labels["to"]]), "|---|---|", *(_row([r["word"], r["to"]]) for r in relations)]
    return "\n".join(out) + "\n"


def append(text, fact):
    """Add a fact at the end of the table of an existing entity."""
    rows = read(text)["tables"].get("facts", [])
    if not rows:
        raise ValueError("No table of facts to add to")
    lines, last = text.replace("\r\n", "\n").split("\n"), rows[-1]
    lines.insert(last["line"] + 1, _row([fact["name"] if c == "name" else "" for c in last["columns"]]))
    return edit("\n".join(lines), fact["name"], {k: v for k, v in fact.items() if v and k != "name"})


def render(text, value_of):
    """Replace {{entity#fact}} in a page by its value. An unknown reference stops the build."""
    def put(found):
        value = value_of(found[1])
        if not value:
            raise ValueError(f"Unknown or empty fact: {found[1]}")
        return value
    return REF.sub(put, text)
