"""Review: what a person decided about a claim. Decisions are lines in a file, so they are versioned like the rest."""
import json

from .evidence import digest, said

DECISIONS = ("accept", "reject", "correct")
FIELDS = ("relation", "subject", "object", "conditions")


def key(document, claim):
    """Names a claim by what it says, so that a decision outlives a new version of the vocabulary."""
    return digest("\n".join([document, *(said(claim.get(k)) for k in FIELDS)]))[:16]


def items(folder):
    """Every claim of the folder with its key and the last decision about it."""
    decided = {r["key"]: r for r in folder.reviews}
    return [{"key": k, "document": id, **{f: x.get(f, "") for f in (*FIELDS, "subject_type")}, "evidence": x["evidence"], "review": decided.get(k)}
            for id, report in folder.claims.items() for x in report["items"] if x["kind"] == "claim" for k in [key(id, x)]]


def decide(folder, claim_key, decision, by, day, reason="", value=None, conditions=None):
    """Record one decision. A rejection or a correction needs a reason, because it teaches the next extraction."""
    if decision not in DECISIONS:
        raise ValueError(f"A decision is one of {', '.join(DECISIONS)}")
    if decision != "accept" and not reason:
        raise ValueError("Say why, in a few words")
    if decision == "correct" and value is None and conditions is None:
        raise ValueError("A correction gives the right value or the right condition")
    if not by:
        raise ValueError("Say who decided. A role is enough")
    found = next((x for x in items(folder) if x["key"] == claim_key), None)
    if not found:
        raise ValueError(f"No claim {claim_key}")
    line = {"key": claim_key, "document": found["document"], "decision": decision, "by": by, "day": day, "claim": {f: found[f] for f in (*FIELDS, "subject_type")},
            **{k: v for k, v in (("reason", reason), ("value", value), ("conditions", conditions)) if v}}
    path = folder.path("reviews.jsonl")
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(line, ensure_ascii=False) + "\n")
    return line
