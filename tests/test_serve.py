"""The MCP server, driven by the official client when it is installed."""
import asyncio
import json
import sys

import pytest

from civic_ontology.folder import Folder
from civic_ontology.serve import Server
from test_chain import folder, held  # noqa: F401

DAY = "2026-01-12"


def test_it_reads_and_never_writes(folder):
    server = Server(held(folder), DAY)
    before = {p: p.read_text() for p in folder.root.rglob("*") if p.is_file()}
    found = server.call("search", {"query": "passport cost child"})["facts"]
    assert found[0]["applies_when"] in ("child under 15", "adult") and {f["value"] for f in found} >= {"86 €", "17 €"}
    assert server.call("read", {"id": found[0]["id"]})["facts"][0]["proof"].startswith("The passport costs")
    assert server.call("about", {})["checked_by_a_person"] == 4
    assert server.call("impact", {"fact": found[0]["id"]})["pages"] == [] and server.call("todo", {})["sources"] == []
    for name, arguments in (("propose", {}), ("search", {}), ("search", {"query": 3}), ("search", {"query": "x", "limit": 99}), ("search", {"query": "x", "other": 1}), ("read", {"id": "../../etc"}), ("__init__", {})):
        with pytest.raises(ValueError):
            server.call(name, arguments)
    assert {p: p.read_text() for p in folder.root.rglob("*") if p.is_file()} == before


def test_a_proposal_waits_and_changes_nothing(folder):
    server = Server(held(folder), DAY, propose=True)
    fact = "procedure/passport#costs"
    assert server.call("propose", {"fact": fact, "value": "90 €", "source": "https://valombre.example/news"}) == {"kept": True, "changed": False}
    assert json.loads((folder.root / "proposals.jsonl").read_text())["value"] == "90 €"
    assert next(f for f in folder.report(DAY)["facts"] if f["id"] == fact)["value"] == "86 €"
    with pytest.raises(ValueError):
        server.call("propose", {"fact": fact, "value": "90 €", "source": "file:///etc/passwd"})


def test_the_public_server_shows_only_what_may_be_published(folder):
    held(folder)
    folder.change("procedure/passport#costs", {"status": "draft"})
    folder.write("sources.json", {"sources": [{"id": "passport", "url": "https://valombre.example/passport", "reuse": "facts"}]})
    facts = Server(folder, DAY, public=True).call("search", {"query": "passport"})["facts"]
    assert len(facts) == 3 and "86 €" not in {f["value"] for f in facts}
    assert "proof" not in Server(folder, DAY, public=True).call("read", {"id": facts[0]["id"]})["facts"][0]


def test_with_the_official_client(folder):
    mcp = pytest.importorskip("mcp")
    from mcp.client.stdio import stdio_client
    held(folder)

    async def talk():
        started = mcp.StdioServerParameters(command=sys.executable, args=["-m", "civic_ontology", "serve", str(folder.root), "--day", DAY])
        async with stdio_client(started) as (read, write), mcp.ClientSession(read, write) as session:
            hello = await session.initialize()
            tools = await session.list_tools()
            good, bad = await session.call_tool("search", {"query": "passport"}), await session.call_tool("read", {"id": "nothing"})
            return hello, tools, good, bad
    hello, tools, good, bad = asyncio.run(talk())
    data = hello.model_dump(by_alias=True)
    assert data["serverInfo"]["name"] == "civic-ontology"
    assert [t.name for t in tools.tools] == ["about", "search", "read", "impact", "todo"]
    assert good.model_dump(by_alias=True)["structuredContent"]["facts"] and bad.model_dump(by_alias=True)["isError"]


def test_noise_on_the_line_gets_an_error_and_not_a_crash():
    server = Server(Folder("examples/valombre"))
    assert server.answer({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    assert server.answer({"jsonrpc": "2.0", "id": 1, "method": "nope"})["error"]["code"] == -32601
