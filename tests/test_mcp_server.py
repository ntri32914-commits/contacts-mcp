import pytest
from mcp import Client, MCPError
from mcp.types import ElicitResult

from contacts import deps
from contacts import repository as repo
from contacts.db import get_conn, init_db
from contacts.mcp_server import mcp

pytestmark = pytest.mark.anyio   # lets pytest run "async def" tests


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(deps, "DB_PATH", tmp_path / "test.db")   # real data is untouched
    conn = get_conn(deps.DB_PATH)
    init_db(conn)
    job = repo.add_group(conn, "Job")                    # group id 1
    repo.add_group(conn, "Family")                       # group id 2
    repo.add_contact(conn, "Bình", "0911111111", job)    # contact id 1
    repo.add_contact(conn, "An", "0922222222", job)      # contact id 2
    yield conn
    conn.close()


async def call(tool, args=None, **client_options):
    async with Client(mcp, **client_options) as client:
        return await client.call_tool(tool, args or {})


def names(conn):
    return [row["name"] for row in repo.list_contacts(conn)]


# Tools

@pytest.mark.parametrize("query, total", [("BÌNH", 1), ("bình", 1), ("Binh", 0), ("%", 0)])
async def test_search(db, query, total):
    result = await call("contacts_search", {"query": query})
    assert result.structured_content["total"] == total


async def test_add_contact(db):
    result = await call("contacts_add", {"name": "Chi", "phone": "0933333333", "group_name": "family"})
    assert result.structured_content == {"id": 3, "name": "Chi", "phone": "0933333333", "group": "Family"}
    assert repo.get_contact(db, 3)["source"] == "agent"


async def test_update_phone(db):
    result = await call("contacts_update_phone", {"contact_id": 1, "new_phone": "0944444444"})
    assert result.structured_content["old_phone"] == "0911111111"
    assert repo.get_contact(db, 1)["phone"] == "0944444444"


@pytest.mark.parametrize("tool, args, message", [
    ("contacts_add", {"name": "Chi", "phone": "0933333333", "group_name": "Nope"}, "Existing groups: Family, Job"),
    ("contacts_add", {"name": "Chi", "phone": "0911111111", "group_name": "Job"}, "belongs to another contact"),
    ("contacts_add", {"name": "Chi", "phone": "123", "group_name": "Job"}, "phone"),
    ("contacts_update_phone", {"contact_id": 99, "new_phone": "0933333333"}, "No contact with id 99"),
    ("contacts_delete_by_group", {"group_name": "Job", "confirmed_ids": [1, 99]}, "Nothing was deleted"),
    ("contacts_delete_contact", {"contact_id": 99}, "No contact with id 99"),
])
async def test_tool_errors(db, tool, args, message):
    result = await call(tool, args)
    assert result.is_error
    assert message in result.content[0].text
    assert names(db) == ["Bình", "An"]   # nothing changed


async def test_delete_by_group_previews_first(db):
    preview = await call("contacts_delete_by_group", {"group_name": "Job"})
    assert preview.structured_content["deleted"] is False
    assert names(db) == ["Bình", "An"]

    await call("contacts_delete_by_group", {"group_name": "Job", "confirmed_ids": [1]})
    assert names(db) == ["An"]


# Elicitation

@pytest.mark.parametrize("answer, left", [
    (ElicitResult(action="accept", content={"confirm": True}), ["An"]),
    (ElicitResult(action="accept", content={"confirm": False}), ["Bình", "An"]),
    (ElicitResult(action="decline"), ["Bình", "An"]),
    (ElicitResult(action="cancel"), ["Bình", "An"]),
])
async def test_delete_contact_asks_the_user(db, answer, left):
    questions = []

    async def fake_user(context, params):
        questions.append(params.message)
        return answer

    result = await call("contacts_delete_contact", {"contact_id": 1}, elicitation_callback=fake_user)
    assert not result.is_error
    assert len(questions) == 1 and "Bình (0911111111)" in questions[0]
    assert names(db) == left


async def test_model_cannot_answer_for_the_user(db):
    async with Client(mcp) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    assert list(tools["contacts_delete_contact"].input_schema["properties"]) == ["contact_id"]


# Resources and prompt

async def test_resources(db):
    async with Client(mcp) as client:
        stats = await client.read_resource("contacts://stats")
        group = await client.read_resource("contacts://group/job")
        with pytest.raises(MCPError, match="No group named"):
            await client.read_resource("contacts://group/Nope")
    assert '"total": 2' in stats.contents[0].text
    assert "Bình" in group.contents[0].text


async def test_review_group_prompt(db):
    async with Client(mcp) as client:
        prompt = await client.get_prompt("review_group", {"group_name": "Job"})
    assert "contacts://group/Job" in prompt.messages[0].content.text
