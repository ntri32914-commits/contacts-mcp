from contextlib import contextmanager
from typing import Annotated, TypedDict

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from contacts import repository as repo
from contacts.deps import get_db
from contacts.errors import DuplicatePhone, NotFound

mcp = MCPServer("contacts")
open_db = contextmanager(get_db)

Name = Annotated[str, Field(min_length=1, max_length=100)]
Phone = Annotated[str, Field(pattern=r"^[0-9]{10}$", description="Exactly 10 digits, no spaces")]
GroupName = Annotated[str, Field(min_length=1, description='Name of an existing group, for example "Job"')]


class Contact(TypedDict):
    id: int
    name: str
    phone: str
    group: str


class SearchResult(TypedDict):
    total: int
    contacts: list[Contact]


class Group(TypedDict):
    name: str
    contact_count: int


class PhoneChange(TypedDict):
    id: int
    name: str
    old_phone: str
    new_phone: str


class DeleteResult(TypedDict):
    deleted: bool
    contacts: list[Contact]


def to_contact(row) -> Contact:
    return {"id": row["id"], "name": row["name"], "phone": row["phone"], "group": row["group_name"]}


def find_group(conn, group_name):
    groups = repo.list_groups(conn)
    for group in groups:
        if group["name"].casefold() == group_name.casefold():
            return group
    names = ", ".join(group["name"] for group in groups)
    raise ToolError(f'No group named "{group_name}". Existing groups: {names}.')


def duplicate_phone(phone):
    return ToolError(f"Phone {phone} belongs to another contact. Ask the user for a different number.")


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
def contacts_search(
    query: Annotated[Name, Field(description="Part of the contact's name")],
    limit: Annotated[int, Field(ge=1, le=50)] = 10,
) -> SearchResult:
    """Find contacts by name to get their phone, group or id. Accents matter: "Binh" does not match "Bình"."""
    with open_db() as conn:
        rows = repo.search_by_name(conn, query)
    return {"total": len(rows), "contacts": [to_contact(row) for row in rows[:limit]]}


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
def contacts_list_groups() -> list[Group]:
    """List all groups with the number of contacts in each. Also use it to find a group's exact name."""
    with open_db() as conn:
        return [{"name": name, "contact_count": count} for name, count in repo.count_by_group(conn)]


@mcp.tool(annotations=ToolAnnotations(destructive_hint=False))
def contacts_add(name: Name, phone: Phone, group_name: GroupName) -> Contact:
    """Add a new contact to an existing group. To change a number, use contacts_update_phone."""
    with open_db() as conn:
        group = find_group(conn, group_name)
        try:
            contact_id = repo.add_contact(conn, name, phone, group["id"], source="agent")
        except DuplicatePhone:
            raise duplicate_phone(phone)
    return {"id": contact_id, "name": name, "phone": phone, "group": group["name"]}


@mcp.tool(annotations=ToolAnnotations(destructive_hint=True, idempotent_hint=True))
def contacts_update_phone(
    contact_id: Annotated[int, Field(ge=1, description="Id from contacts_search")],
    new_phone: Phone,
) -> PhoneChange:
    """Change one contact's phone number. Call contacts_search first to get the id.
    If several people match, ask the user which one."""
    with open_db() as conn:
        contact = repo.get_contact(conn, contact_id)
        try:
            repo.update_phone(conn, contact_id, new_phone, source="agent")
        except NotFound:
            raise ToolError(f"No contact with id {contact_id}. Call contacts_search to find the right id.")
        except DuplicatePhone:
            raise duplicate_phone(new_phone)
    return {"id": contact_id, "name": contact["name"], "old_phone": contact["phone"], "new_phone": new_phone}


@mcp.tool(annotations=ToolAnnotations(destructive_hint=True))
def contacts_delete_by_group(
    group_name: GroupName,
    confirmed_ids: Annotated[
        list[int] | None, Field(min_length=1, description="Ids the user approved. Leave out to preview")
    ] = None,
) -> DeleteResult:
    """Delete contacts in a group. The group is kept. This cannot be undone.
    First call without confirmed_ids to preview, show the list to the user,
    then call again with the ids the user approved."""
    with open_db() as conn:
        group = find_group(conn, group_name)
        members = {row["id"]: to_contact(row) for row in repo.list_contacts(conn, group["id"])}
        if confirmed_ids is None:
            return {"deleted": False, "contacts": list(members.values())}
        ids = sorted(set(confirmed_ids))
        wrong = [i for i in ids if i not in members]
        if wrong:
            raise ToolError(
                f'Ids {", ".join(map(str, wrong))} are not in group "{group["name"]}". '
                "Nothing was deleted. Preview again."
            )
        repo.delete_contacts(conn, ids)
    return {"deleted": True, "contacts": [members[i] for i in ids]}
