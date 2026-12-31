"""The `civic` command. Every step of the method, on one folder of text files."""
import argparse
import json
from pathlib import Path
import sys

from . import __version__, engine, evidence, rdf
from .build import build
from .coherence import MEANING, coherence
from .collect import collect
from .extract import extract, quote_of
from .folder import Folder, today
from .history import history
from .hold import hold
from .models import Pending, model as model_from
from .review import DECISIONS, decide, items
from .search import of_facts, score
from .serve import Server
from .watch import refresh, regenerate


def many(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def told(done):
    return "\n".join([f"{many(len(done['changed']), 'fact')} changed, {len(done['added'])} added, {len(done['removed'])} removed",
                      *(f"  {label:<11} {x}" for label, rows in (("changed", done["changed"]), ("recomputed", done["impact"]["recomputed"]), ("to review", done["impact"]["check"]), ("to rebuild", done["impact"]["pages"])) for x in rows)])


def do_collect(f, o):
    out = collect(f, o.source)
    return out, "\n".join(f"{v:<10} {k}" for k, v in out.items()) or "Nothing to collect. Sources with their own reader are collected by that reader."


def do_induce(f, o):
    from . import induce, markdown
    captures = f.captures
    chosen = [captures[i] for i in o.source] if o.source else list(captures.values())
    if not chosen:
        raise ValueError("Collect a few representative pages first")
    held = f.root / "ONTOLOGY.md"
    before = f.model() if held.exists() else None
    if not before and not (o.name and o.scope):
        raise ValueError("A new ontology needs --name and --scope")
    head = {k: before[k] for k in ("name", "scope", "language", "version") if before.get(k)} if before else {"name": o.name, "scope": o.scope, "version": "1", "language": o.language}
    current = {k: {n: t["meaning"] for n, t in before[k].items()} for k in ("types", "properties", "relations")} if before and before["types"] else None
    text = induce.propose(chosen, model_from(o.model, f.root, o.run_number), {**head, "every": 30, "induced_from": ", ".join(c["id"] for c in chosen)}, current)
    path = f.write("ONTOLOGY.draft.md" if before else "ONTOLOGY.md", text)
    after = markdown.model({"ONTOLOGY.md": text})
    diff = induce.compare(before, after) if before else None
    lines = [f"Draft written to {path}: {many(len(after['types']), 'type')}, {len(after['properties'])} properties, {many(len(after['relations']), 'relation')}. Read it, edit it, then run civic freeze."]
    return {"path": str(path), "changes": diff}, "\n".join(lines + [f"  {k} {w}: {', '.join(v)}" for k, d in (diff or {}).items() for w, v in d.items() if v])


def do_freeze(f, o):
    """The decision belongs to a person, so the command asks who took it."""
    path = f.root / "ONTOLOGY.md"
    lines = path.read_text("utf-8").split("\n")
    end = lines.index("---", 1)
    head = [x for x in lines[1:end] if not x.startswith(("status:", "reviewed:", "reviewed_by:"))]
    path.write_text("\n".join(["---", *head, f"reviewed: {o.day}", f"reviewed_by: {o.by}", *lines[end:]]), "utf-8")
    v = f.vocabulary
    mark = evidence.freeze(v["version"], v["relations"], v["types"])
    return {"schema": mark}, f"Vocabulary {v['version']} approved by {o.by}, fingerprint {mark[:12]}"


def do_extract(f, o):
    counts = extract(f, model_from(o.model, f.root, o.run_number), o.source, cpsv=o.cpsv, summary=True)
    lines = []
    for key, row in counts.items():
        line = f"{key}: {many(row['claim'], 'claim')}, {row['rejected']} rejected"
        if o.cpsv:
            line += f", {row['services']} service candidates, {row['gaps']} with missing fields, {row['conditional']} conditional"
        else:
            del row["rejected"]  # Keep the original JSON interface.
        lines.append(line)
    return counts, "\n".join(lines)


def do_review(f, o):
    if o.claim:
        if not (o.decision and o.by):
            raise ValueError("A decision needs accept, reject or correct, and --by")
        line = decide(f, o.claim, o.decision, o.by, o.day, o.reason, o.value, o.condition)
        return line, f"{o.decision}: {line['claim']['object']}"
    captures = f.captures
    waiting = [{**x, "quote": quote_of(x, captures[x["document"]])} for x in items(f) if not x["review"]]
    return waiting, "\n\n".join(f"{x['key']}  {x['document']}\n  {x['subject']} · {x['relation']} = {x['object']}\n  when: {x['conditions'] or 'always, says the page'}\n  proof: {x['quote']}" for x in waiting) or "Nothing to review"


def do_hold(f, o):
    out = hold(f, o.drafts)
    f.sync(o.day)
    return out, f"{many(len(out['added']), 'fact')} added, {len(out['confirmed'])} confirmed, {many(len(out['linked']), 'link')}, {out['waiting']} waiting for a person, {out['rejected']} rejected"


def do_check(f, o):
    report, doubts = f.report(o.day, o.parents), [] if o.states else coherence(f, o.day)
    drafts = sum(bool(x.get("draft")) for x in report["facts"])
    lines = [*(f"broken  {e}" for e in report["errors"]), f"{many(report['counts']['facts'], 'fact')}, {report['counts']['open']} to handle, {many(drafts, 'draft')}",
             *(f"  {x['state']:<11} {x['id']}" for x in report["facts"] if x["state"] not in ("current", "archive"))]
    for kind, meaning in MEANING.items():
        found = [d for d in doubts if d["kind"] == kind]
        if found:
            lines += ["", f"{meaning} ({len(found)})", *(f"  {' and '.join(d['facts'])}{': ' + d['note'] if d['note'] else ''}" for d in found)]
    return {**report, "doubts": doubts}, "\n".join(lines), 1 if report["errors"] else 0


def do_sync(f, o):
    done = f.sync(o.day, o.parents)
    return {k: done[k] for k in ("changed", "added", "removed", "impact")}, told(done)


def do_set(f, o):
    f.sync(o.day, o.parents)
    f.change(o.fact, {"value": o.value, "checked": o.day, **({"source": o.source} if o.source else {})})
    return do_sync(f, o)


def do_confirm(f, o):
    done = f.confirm(o.fact, o.day)
    return {"confirmed": o.fact}, f"{many(len(o.fact), 'fact')} confirmed, {done['report']['counts']['open']} left to handle"


def do_observe(f, o):
    types = {e["id"]: e["type"] for e in f.model()["entities"]}
    out = f.observe(json.loads(o.file.read_text("utf-8")), lambda fact, seen: types.get(fact["entity"]) in o.accept, o.day)
    lines = [f"{len(out['edits'])} read again, {len(out['proposed'])} waiting for a decision, {len(out['unknown'])} unknown", *(f"  {k}: the source says {p['value'] or 'nothing'}" for k, p in out["proposed"].items())]
    if out["sync"]["changed"]:
        lines.append(told(out["sync"]))
    return {k: v for k, v in out.items() if k != "sync"}, "\n".join(lines)


def do_plan(f, o):
    rows = engine.plan(f.report(o.day, o.parents), o.within)
    return rows, "\n".join(f"{', '.join(x['reasons']):<12} {x['source'] or 'no source'}  {many(len(x['facts']), 'fact')}" for x in rows) or "Nothing to read again"


def do_turns(f, o):
    rows = engine.turns(f.report(o.day, o.parents), o.within)
    lines = [f"{x['day']}\n" + "\n".join(f"  {label:<11} {i}" for label, ids in (("ends", x["ends"]), ("starts", x["starts"]), ("recomputed", x["recomputed"]), ("to review", x["check"]), ("to rebuild", x["pages"])) for i in ids) for x in rows]
    return rows, "\n".join(lines) or "Nothing starts or ends"


def do_refresh(f, o):
    out = refresh(f, o.day)
    return out, "\n".join([f"{many(len(out['renewed']), 'fact')} still supported by the page, {len(out['gone'])} whose passage is gone, {many(len(out['extract']), 'page')} to extract again",
                           *(f"  gone     {x}" for x in out["gone"]), *(f"  extract  {x}" for x in out["extract"])])


def do_copies(f, o):
    found = engine.copies(f.model(), f.report(o.day, o.parents))
    if o.write:
        for x in found:
            if len(x["facts"]) == 1:
                path = f.path(x["page"])
                path.write_text(x["pattern"].sub("{{%s}}" % x["facts"][0], path.read_text("utf-8")), "utf-8")
    rows = [{k: v for k, v in x.items() if k != "pattern"} for x in found]
    return rows, "\n".join(f"{x['page']}: {x['value']} ({x['times']}), {'choose between ' + ' and '.join(x['facts']) if len(x['facts']) > 1 else x['facts'][0]}" for x in rows) or "No copy found"


def do_build(f, o):
    out = build(f, o.out, o.day, o.parents, o.drafts)
    return out, f"{many(out['pages'], 'page')}, {many(out['views'], 'view')} and {many(out['facts'], 'fact')} written to {o.out}. {many(out['held_back'], 'fact')} held back (draft, internal or not reusable)."


def do_rdf(f, o):
    out = rdf.export(f, o.out, o.day, o.parents, o.drafts, o.base)
    return out, f"{many(out['facts'], 'fact')} in {out['triples']} triples written to {o.out}, {many(out['services'], 'public service')} mapped. {many(out['held_back'], 'fact')} held back (draft, internal or not reusable). Validate separately with tools/check_cpsv_ap.py."


def do_regenerate(f, o):
    out = regenerate(f, model_from(o.model, f.root, o.run_number), o.source, o.schema.read_text("utf-8") if o.schema else None, cpsv=o.cpsv)
    t = out["totals"]
    return out, "\n".join([f"{t['same']} same, {t['reworded']} reworded, {t['changed']} changed, {t['gone']} no longer found, {t['added']} new, {t['rejected']} rejected. Nothing was written.",
                           *(f"  changed  {p}: {c['before']['object']} -> {c['after']['object']}" for p, x in out["pages"].items() for c in x["changed"]),
                           *(f"  came back after a rejection: {k}" for k in out["returned"])])


def do_score(f, o):
    out = score(f, o.day)
    return out, "\n".join([f"{'':<14}{'text':>6}{'facts':>7}{'or condition':>14}   on {many(out['total'], 'question')}", *(f"{label:<14}{out[k]['text']:>6}{out[k]['facts']:>7}{out[k]['condition']:>14}" for k, label in (("first", "first result"), ("in_three", "first three"), ("in_five", "first five")))])


def do_search(f, o):
    report = f.report(o.day)
    by = {x["id"]: x for x in report["facts"]}
    found = [by[i] for i in of_facts(report).find(" ".join(o.words), o.limit)]
    return found, "\n".join(f"{x['value']}{' (' + x['condition'] + ')' if x.get('condition') else ''}\n  {x['id']}  {x['source']}, read on {x['collected']}" for x in found) or "Nothing found"


def do_history(f, o):
    rows = history(f, o.fact)
    return rows, "\n".join(f"{x['day']}  {x['value'] or '(removed)'}\n  {x['commit']} {x['why']}  {x['source']}" for x in rows) or "No commit holds this fact yet"


def do_serve(f, o):
    Server(f, o.fixed_day, o.propose, o.public).run()


def do_gather(o):
    out = engine.gather([json.loads(p.read_text("utf-8")) for p in o.reports], o.name, o.scope or o.name, o.day)
    o.out.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    return out, f"{many(len(out['levels']), 'level')}, {many(out['counts']['facts'], 'fact')}, {len(out['repeated'])} held at several levels"


def do_audit(o):
    """One capture and its claims in a single file, offline."""
    run = lambda p: evidence.audit(**json.loads(p.read_text("utf-8")))
    report = run(o.input)
    out = {"counts": evidence.counts(report)} if o.summary else report
    if o.previous:
        out = {**out, "changes": evidence.changes(run(o.previous), report)}
    return out, json.dumps(out, indent=2, ensure_ascii=False), 1 if report["rejected"] else 0


def parser():
    top = argparse.ArgumentParser(prog="civic", description="Public information handled as source code. Every command works on one folder of text files.")
    top.add_argument("--version", action="version", version=__version__)
    sub = top.add_subparsers(dest="command", metavar="command", required=True)

    def add(name, run, help, folder=True, model=False, sources=False):
        p = sub.add_parser(name, help=help, description=help)
        p.set_defaults(run=run, folder=None)
        if folder:
            p.add_argument("folder", type=Path)
        p.add_argument("--day", default=None, metavar="YYYY-MM-DD", help="defaults to today")
        p.add_argument("--json", action="store_true", help="print the full result as JSON")
        p.add_argument("--parent", type=Path, action="append", default=[], help="published report of the level above")
        if model:
            p.add_argument("--model", default="recorded", help="recorded, agent:<name>, cmd:<command> or chat:<address>#<model>#<KEY_NAME>")
            p.add_argument("--run", dest="run_number", type=int, default=1, help="ask the same questions another time, to measure stability")
        if sources:
            p.add_argument("source", nargs="*", help="only these sources")
        return p

    add("collect", do_collect, "read the declared sources and keep what they say", sources=True)
    p = add("induce", do_induce, "propose a vocabulary from the captures, as a draft", model=True, sources=True)
    p.add_argument("--name"), p.add_argument("--scope"), p.add_argument("--language", default="en")
    add("freeze", do_freeze, "record that a person approved the vocabulary").add_argument("--by", required=True)
    p = add("extract", do_extract, "extract claims and check each quote", model=True, sources=True)
    p.add_argument("--cpsv", action="store_true", help="request service evidence using cpsv-ap.json in the same model call")
    p = add("review", do_review, "list what waits for a person, or record a decision")
    p.add_argument("claim", nargs="?"), p.add_argument("decision", nargs="?", choices=DECISIONS)
    p.add_argument("--by"), p.add_argument("--reason", default=""), p.add_argument("--value"), p.add_argument("--condition")
    add("hold", do_hold, "write the accepted claims as facts").add_argument("--drafts", action="store_true", help="also hold what nobody has checked, marked as a draft")
    add("check", do_check, "state of every fact and what looks wrong, exit 1 if the files are broken").add_argument("--states", action="store_true", help="leave out the coherence checks")
    add("sync", do_sync, "record the current values and say what the changes trigger")
    p = add("set", do_set, "change a value, then sync")
    p.add_argument("fact"), p.add_argument("value"), p.add_argument("--source")
    add("confirm", do_confirm, "someone checked these facts today").add_argument("fact", nargs="+")
    p = add("observe", do_observe, "take in a new collection made elsewhere")
    p.add_argument("file", type=Path), p.add_argument("--accept", type=lambda s: s.split(","), default=[], metavar="TYPE,TYPE")
    add("plan", do_plan, "sources to read again now, for a crawler").add_argument("--within", type=int, default=0, metavar="DAYS")
    add("turns", do_turns, "values that start or end, and the pages they reach").add_argument("--within", type=int, default=0, metavar="DAYS")
    add("refresh", do_refresh, "compare the facts with the latest captures, without a model")
    add("copies", do_copies, "pages that repeat a value instead of citing it").add_argument("--write", action="store_true")
    p = add("build", do_build, "pages with their values, tables by theme, civic.json and the web view")
    p.add_argument("out", type=Path), p.add_argument("--drafts", action="store_true", help="include unchecked facts, for a private preview")
    p = add("rdf", do_rdf, "the published facts in Turtle and JSON-LD, in CPSV-AP terms too when the folder holds cpsv-ap.json")
    p.add_argument("out", type=Path), p.add_argument("--drafts", action="store_true", help="include unchecked facts, for a private preview")
    p.add_argument("--base", metavar="IRI", help="start of every address, urn:civic:<scope>: by default")
    p = add("regenerate", do_regenerate, "extract again and compare, without writing anything", model=True, sources=True)
    p.add_argument("--cpsv", action="store_true", help="replay service evidence extraction")
    p.add_argument("--schema", type=Path, help="another ONTOLOGY.md to try")
    add("score", do_score, "measure how well the facts answer questions.tsv, against the plain text")
    p = add("search", do_search, "find facts by words")
    p.add_argument("words", nargs="+"), p.add_argument("--limit", type=int, default=5)
    add("history", do_history, "when a value changed, and why").add_argument("fact")
    p = add("serve", do_serve, "local MCP server, read-only")
    p.add_argument("--public", action="store_true", help="only what build would publish"), p.add_argument("--propose", action="store_true", help="let assistants suggest corrections, kept for a person")
    p = add("gather", do_gather, "the level above several published reports", folder=False)
    p.add_argument("out", type=Path), p.add_argument("reports", type=Path, nargs="+"), p.add_argument("--name", required=True), p.add_argument("--scope")
    p = add("audit", do_audit, "check one capture and its claims, offline", folder=False)
    p.add_argument("input", type=Path), p.add_argument("--previous", type=Path), p.add_argument("--summary", action="store_true")
    return top


def main(argv=None):
    o = parser().parse_args(argv)
    o.fixed_day, o.day = o.day, o.day or today()
    try:
        o.parents = [json.loads(p.read_text("utf-8")) for p in o.parent]
        done = o.run(Folder(o.folder), o) if o.folder else o.run(o)
        if done:
            data, text, *code = done
            print(json.dumps(data, ensure_ascii=False, indent=1) if o.json else text)
            sys.exit(code[0] if code else 0)
    except Pending as wait:
        print(f"Waiting for your answer. Read each file below, write the JSON answer next to it with the same name and .json, then run the same command again.\n{wait}")
        sys.exit(3)
    except (ValueError, KeyError, TypeError, OSError) as e:
        print(f"civic {o.command}: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
