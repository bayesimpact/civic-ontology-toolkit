"""Any language model, behind one call: a request goes in, JSON comes out.

A model here is a function `ask(request)`. Four are ready: a command, an OpenAI-compatible address, the coding agent
that is running the tool, and a recording. A recording replays what a model answered, so a notebook runs without a key
and a test without a network.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import subprocess
from urllib import request as http

from .evidence import digest


class Pending(Exception):
    """The request is written in a file and waits for an agent to answer it."""


def prompt(request):
    parts = [request["instructions"]]
    parts += [f"## {k}\n{v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, indent=1)}" for k, v in request.items() if k != "instructions"]
    return "\n\n".join(parts)


def parse(text):
    """The first JSON value of an answer, with or without a code fence around it."""
    starts = [i for i in (text.find("["), text.find("{")) if i >= 0]
    if not starts:
        raise ValueError("The model did not answer in JSON")
    try:
        return json.JSONDecoder().raw_decode(text[min(starts):])[0]
    except json.JSONDecodeError as e:
        raise ValueError(f"The model answered with broken JSON: {e}") from None


def command(line, timeout=900):
    """A program that reads the request on its standard input, such as `claude -p` or `ollama run`."""
    def ask(request):
        ran = subprocess.run(shlex.split(line), input=prompt(request), capture_output=True, text=True, timeout=timeout)
        if ran.returncode:
            raise ValueError(f"The command failed: {(ran.stderr or ran.stdout)[-300:]}")
        return parse(ran.stdout)
    ask.name = line
    return ask


def chat(base, model, key=None, timeout=900):
    """Any address that speaks the OpenAI chat format. The key stays in the environment, under the name given."""
    def ask(request):
        headers = {"Content-Type": "application/json", **({"Authorization": f"Bearer {os.environ[key]}"} if key else {})}
        body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt(request)}]}).encode()
        with http.urlopen(http.Request(f"{base.rstrip('/')}/chat/completions", body, headers), timeout=timeout) as answer:
            return parse(json.load(answer)["choices"][0]["message"]["content"])
    ask.name = model
    return ask


def recorded(folder, live=None, name=None):
    """Replay an answer when the exact same request was already made. Otherwise ask `live` and keep its answer."""
    folder = Path(folder)

    def ask(request):
        path = folder / f"{digest(prompt(request))[:16]}.json"
        if path.exists():
            kept = json.loads(path.read_text("utf-8"))
            ask.name = kept["model"]
            return kept["answer"]
        if not live:
            raise ValueError(f"No recording for this request in {folder}. The text, the schema or the instructions changed: pass a model.")
        answer = live(request)
        folder.mkdir(parents=True, exist_ok=True)
        kept = {"model": name or live.name, "date": datetime.now(timezone.utc).date().isoformat(), "answer": answer}
        path.write_text(json.dumps(kept, ensure_ascii=False, indent=1) + "\n", "utf-8")
        ask.name = kept["model"]
        return answer
    ask.name = name or getattr(live, "name", "recorded")
    return ask


def agent(folder, name="agent"):
    """The coding agent at work answers by itself, without any key.

    Each request becomes `pending/<id>.md`. The agent writes its answer in `pending/<id>.json` and runs the command again.
    """
    folder = Path(folder)

    def ask(request):
        text = prompt(request)
        question, answer = (folder / "pending" / f"{digest(text)[:16]}.{x}" for x in ("md", "json"))
        if not answer.exists():
            question.parent.mkdir(parents=True, exist_ok=True)
            question.write_text(text + "\n", "utf-8")
            raise Pending(str(question))
        value = parse(answer.read_text("utf-8"))
        question.unlink(missing_ok=True)
        answer.unlink()
        return value
    ask.name = name
    return ask


def model(spec, folder=None, run=1):
    """From the command line: `recorded`, `agent:<your name>`, `cmd:claude -p`, or `chat:https://host/v1#model#KEY_NAME`.

    Answers are kept. Another `run` asks the same questions again, to see how much a model changes its mind.
    """
    kind, _, rest = spec.partition(":")
    kept = Path(folder) / "recordings" / ("" if run == 1 else f"run-{run}")
    if kind == "agent":
        return recorded(kept, agent(folder, rest or "agent"))
    if kind == "recorded":
        return recorded(kept)
    if kind == "cmd" and rest:
        return recorded(kept, command(rest))
    if kind == "chat" and rest:
        base, _, tail = rest.partition("#")
        name, _, key = tail.partition("#")
        return recorded(kept, chat(base, name, key or None))
    raise ValueError(f"Unknown model: {spec}. Use recorded, agent:<name>, cmd:<command> or chat:<address>#<model>#<KEY_NAME>.")
