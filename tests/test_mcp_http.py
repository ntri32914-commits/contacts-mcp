import httpx2
import pytest
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from contacts import api, deps

URL = "http://localhost/mcp"
TOKEN = {"Authorization": "Bearer test-token"}


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.parametrize("headers, status", [
    ({}, 401),                                             # no token
    ({"Authorization": "Bearer wrong"}, 401),
    ({**TOKEN, "Host": "evil.example"}, 421),              # right token, unknown host
    ({**TOKEN, "Host": "localhost", "Origin": "http://evil.example"}, 403),   # call from another website
])
def test_mcp_is_protected(client, headers, status):
    assert client.post("/mcp", headers=headers, json={}).status_code == status


@pytest.mark.anyio
async def test_call_tool_over_http(tmp_path, monkeypatch):
    monkeypatch.setattr(deps, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setenv("API_TOKEN", "test-token")
    async with (
        api.lifespan(api.app),
        httpx2.AsyncClient(transport=httpx2.ASGITransport(app=api.app), headers=TOKEN) as http,
        Client(streamable_http_client(URL, http_client=http)) as mcp_client,
    ):
        result = await mcp_client.call_tool("contacts_search", {"query": "JOHN"})
    assert result.structured_content["total"] == 1


@pytest.mark.anyio
async def test_app_needs_a_token_to_start(monkeypatch):
    monkeypatch.delenv("API_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="API_TOKEN"):
        async with api.lifespan(api.app):
            pass
