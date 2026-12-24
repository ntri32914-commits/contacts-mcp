import re
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from contacts.deps import Db, User, check_password
from contacts.errors import DuplicatePhone, GroupNotFound, NotFound
from contacts.repository import add_contact, delete_contact, list_contacts, list_groups, update_phone

router = APIRouter(dependencies=[Depends(check_password)])
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


ERRORS = {
    "bad_phone": "Số điện thoại phải có đúng 10 chữ số",
    "duplicate_phone": "Số điện thoại này đã có trong danh bạ",
    "bad_group": "Nhóm không tồn tại",
    "not_found": "Không tìm thấy liên hệ",
}


def back_home(error=None):
    url = f"/?error={error}" if error else "/"
    return RedirectResponse(url=url, status_code=303)


def is_phone(text):
    return re.fullmatch(r"[0-9]{10}", text) is not None


@router.get("/")
def home(request: Request, conn: Db, user: User, group_id: str = "", error: str = ""):
    selected = int(group_id) if group_id.isdecimal() else None
    return templates.TemplateResponse(request, "contacts.html", {
        "user": user,
        "groups": list_groups(conn),
        "contacts": list_contacts(conn, selected),
        "selected": selected,
        "error": ERRORS.get(error),
    })


@router.post("/contacts/{contact_id}/changephone")
def change_phone(contact_id: int, phone_in: Annotated[str, Form()], conn: Db):
    if not is_phone(phone_in):
        return back_home("bad_phone")
    try:
        update_phone(conn, contact_id, phone_in, source="web")
    except DuplicatePhone:
        return back_home("duplicate_phone")
    except NotFound:
        return back_home("not_found")
    return back_home()


@router.post("/contacts/{contact_id}/delete")
def remove_contact(contact_id: int, conn: Db):
    try:
        delete_contact(conn, contact_id)
    except NotFound:
        return back_home("not_found")
    return back_home()


@router.post("/contacts")
def create_contact(
    name: Annotated[str, Form()],
    phone: Annotated[str, Form()],
    group_id: Annotated[int, Form()],
    conn: Db,
):
    if not is_phone(phone):
        return back_home("bad_phone")
    try:
        add_contact(conn, name, phone, group_id, source="web")
    except GroupNotFound:
        return back_home("bad_group")
    except DuplicatePhone:
        return back_home("duplicate_phone")
    return back_home()
