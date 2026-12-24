import sqlite3

import pytest

from contacts.repository import add_contact, count_by_group, delete_contact, get_contact, update_phone


def test_add_contact(conn):
    binh = add_contact(conn, "Binh", "0912345678", 2)
    assert get_contact(conn, binh)["name"] == "Binh"


def test_add_duplicate_phone(conn):
    with pytest.raises(sqlite3.IntegrityError):
        add_contact(conn, "Binh", "0911111111", 2)


def test_add_to_missing_group(conn):
    with pytest.raises(sqlite3.IntegrityError):
        add_contact(conn, "Binh", "0912345678", 99)


def test_update_phone(conn):
    assert update_phone(conn, 1, "0922222222") == True
    assert get_contact(conn, 1)["phone"] == "0922222222"


def test_update_phone_missing_contact(conn):
    assert update_phone(conn, 99, "0922222222") == False


def test_delete_twice(conn):
    assert delete_contact(conn, 1) == True
    assert delete_contact(conn, 1) == False


def test_count_by_group(conn):
    assert count_by_group(conn) == [("Family", 1), ("Job", 0)]
