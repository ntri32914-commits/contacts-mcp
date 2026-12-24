import asyncio
import json
import logging

from mcp import Client

from contacts import deps
from contacts.db import get_conn, init_db
from contacts.mcp_server import mcp
from contacts.repository import add_contact, add_group

logging.disable(logging.INFO)

deps.DB_PATH = deps.DB_PATH.parent / "demo.db"
deps.DB_PATH.unlink(missing_ok=True)


def create_data():
    conn = get_conn(deps.DB_PATH)
    init_db(conn)
    family = add_group(conn, "Family")
    add_group(conn, "Job")
    gym = add_group(conn, "Gym")
    add_contact(conn, "An", "0911111111", family)
    add_contact(conn, "Bình", "0922222222", gym)
    add_contact(conn, "Dung", "0944444444", gym)
    conn.close()


def show_tool(tool):
    print(f"\n{tool.name}: {tool.description}")
    for name, schema in tool.input_schema["properties"].items():
        print(f"    {name}: {json.dumps(schema, ensure_ascii=False)}")


async def main():
    async with Client(mcp) as client:
        async def call(tool, **args):
            result = await client.call_tool(tool, args)
            text = result.content[0].text if result.is_error else json.dumps(result.structured_content, ensure_ascii=False)
            print(f"\n{tool} {args}\n    is_error={result.is_error} {text}")

        print("== What the agent sees ==")
        for tool in (await client.list_tools()).tools:
            show_tool(tool)

        print("\n== Good calls ==")
        await call("contacts_search", query="An")
        await call("contacts_update_phone", contact_id=2, new_phone="0933333333")
        await call("contacts_add", name="Chi", phone="0987654321", group_name="job")
        await call("contacts_list_groups")
        await call("contacts_delete_by_group", group_name="gym")
        await call("contacts_delete_by_group", group_name="gym", confirmed_ids=[2, 3])

        print("\n== Bad calls ==")
        await call("contacts_update_phone", contact_id=99, new_phone="0933333333")
        await call("contacts_add", name="Em", phone="0911111111", group_name="Job")
        await call("contacts_add", name="Em", phone="0955555555", group_name="Work")
        await call("contacts_update_phone", contact_id=1, new_phone="090123")
        await call("contacts_delete_by_group", group_name="Family", confirmed_ids=[1, 4])
        await call("contacts_list_groups")


create_data()
asyncio.run(main())
