"""Collection and remote models, against a server that runs in the test itself."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import threading

import pytest

from civic_ontology import collect, models
from civic_ontology.folder import Folder

PAGE = "<html><head><title>Town hall</title><style>x</style></head><body><nav>Menu</nav><main><h1>Hours</h1><p>Open from <b>9 am</b></p><ul><li>Monday</li></ul><table><tr><th>Day</th><td>Friday</td></tr></table><script>no()</script></main><footer>Legal</footer></body></html>"


@pytest.fixture
def site():
    seen, answers = [], {"/robots.txt": (200, "text/plain", "User-agent: *\nDisallow: /private\n"), "/hours": (200, "text/html; charset=utf-8", PAGE), "/pdf": (200, "application/pdf", "x"), "/busy": (429, "text/plain", ""), "/away": (302, "http://elsewhere.example/", "")}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, status, kind, text):
            self.send_response(status)
            self.send_header("Location" if status == 302 else "Content-Type", kind)
            self.end_headers()
            self.wfile.write(text.encode())

        def do_GET(self):
            seen.append((self.path, self.headers["User-Agent"]))
            self.reply(*answers.get(self.path, (404, "text/plain", "")))

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append((self.path, self.headers.get("Authorization"), body))
            self.reply(200, "application/json", json.dumps({"choices": [{"message": {"content": "```json\n[{\"a\": 1}]\n```"}}]}))
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", seen, answers
    server.shutdown()


def test_a_page_becomes_readable_text(site):
    assert collect.Reader(delay=0).read(f"{site[0]}/hours") == ("Town hall", "# Hours\n\nOpen from 9 am\n\n- Monday\n\n| Day | Friday")


def test_a_refusal_is_respected_and_keeps_the_former_capture(site, tmp_path):
    base, seen, answers = site
    folder = Folder(tmp_path)
    folder.write("ONTOLOGY.md", "---\ncivic_ontology: 1\nname: T\nscope: t\n---\n")
    folder.write("sources.json", {"sources": [{"id": n, "url": f"{base}/{n}"} for n in ("hours", "private", "pdf", "missing", "away")] + [{"id": "own", "url": "x", "reader": "mine"}]})
    out = collect.collect(folder, reader=collect.Reader(delay=0))
    assert out["hours"] == "new" and "own" not in out
    assert "robots.txt" in out["private"] and "its own reader" in out["pdf"] and "404" in out["missing"] and "another site" in out["away"]
    assert "/private" not in [s[0] for s in seen] and {s[1] for s in seen} == {collect.AGENT}
    assert collect.collect(folder, ["hours"], collect.Reader(delay=0)) == {"hours": "same"}
    answers["/hours"] = answers["/busy"]
    assert "429" in collect.collect(folder, ["hours"], collect.Reader(delay=0))["hours"]
    assert "9 am" in folder.captures["hours"]["text"]
    assert (tmp_path / "local/captures/hours.json").exists()  # nobody said this text can be shown, so it stays out of Git


def test_a_site_that_refuses_is_not_asked_again(site):
    reader = collect.Reader(delay=0)
    for _ in range(2):
        with pytest.raises(collect.Refused):
            reader.read(f"{site[0]}/busy")
    assert [s[0] for s in site[1]].count("/busy") == 1


def test_requests_are_spaced(site, monkeypatch):
    waits = []
    monkeypatch.setattr(collect.time, "sleep", waits.append)
    collect.Reader(delay=5).read(f"{site[0]}/hours")
    assert len(waits) == 1 and 4 < waits[0] <= 5


def test_any_address_that_speaks_the_chat_format(site, monkeypatch):
    monkeypatch.setenv("SOME_KEY", "secret")
    assert models.chat(f"{site[0]}/v1", "small", "SOME_KEY")({"instructions": "Read"}) == [{"a": 1}]
    path, key, body = site[1][-1]
    assert (path, key, body["model"]) == ("/v1/chat/completions", "Bearer secret", "small") and body["messages"][0]["content"].startswith("Read")
