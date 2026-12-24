import pytest

from contacts.errors import DuplicatePhone, GroupNotFound, NotFound
from contacts.repository import add_contact, count_by_group, delete_contact, get_contact, update_phone


def test_add_contact(conn):
    binh = add_contact(conn, "Binh", "0912345678", 2)
    assert get_contact(conn, binh)["name"] == "Binh"


def test_add_duplicate_phone(conn):
    with pytest.raises(DuplicatePhone):
        add_contact(conn, "Binh", "0911111111", 2)


def test_add_to_missing_group(conn):
    with pytest.raises(GroupNotFound):
        add_contact(conn, "Binh", "0912345678", 99)


def test_update_phone(conn):
    update_phone(conn, 1, "0922222222")
    assert get_contact(conn, 1)["phone"] == "0922222222"


def test_update_phone_missing_contact(conn):
    with pytest.raises(NotFound):
        update_phone(conn, 99, "0922222222")


def test_delete_twice(conn):
    delete_contact(conn, 1)
    with pytest.raises(NotFound):
        delete_contact(conn, 1)


def test_count_by_group(conn):
    assert count_by_group(conn) == [("Family", 1), ("Job", 0)]
