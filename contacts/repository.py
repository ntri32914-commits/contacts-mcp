import sqlite3

from contacts.errors import DuplicatePhone, GroupNotFound, NotFound


def add_group(conn, name):
    with conn:
        cursor = conn.execute("INSERT INTO groups (name) VALUES (?)", (name,))
    return cursor.lastrowid 

def add_contact(conn, name, phone, group_id, source="api"):
    try:
        with conn:
            cursor = conn.execute(
                "INSERT INTO contacts (name, phone, group_id, source) VALUES (?, ?, ?, ?)",
                (name, phone, group_id, source)
            )
    except sqlite3.IntegrityError as e:
        if e.sqlite_errorname == "SQLITE_CONSTRAINT_FOREIGNKEY":
            raise GroupNotFound from e
        if e.sqlite_errorname == "SQLITE_CONSTRAINT_UNIQUE":
            raise DuplicatePhone from e
        raise
    return cursor.lastrowid

def update_phone(conn, contact_id, new_phone, source="api"):
    try:
        with conn:
            cursor = conn.execute(
                "UPDATE contacts SET phone = ?, source = ? WHERE id = ?",
                (new_phone, source, contact_id)
            )
    except sqlite3.IntegrityError as e:
        if e.sqlite_errorname == "SQLITE_CONSTRAINT_UNIQUE":
            raise DuplicatePhone from e
        raise
    if cursor.rowcount == 0:
        raise NotFound

def delete_contact(conn, contact_id):
    with conn:
        cursor = conn.execute(
            "DELETE FROM contacts WHERE id = ?",
            (contact_id,)
        )
    if cursor.rowcount == 0:
        raise NotFound

def delete_contacts(conn, contact_ids):
    # One transaction: if any contact is missing, nothing is deleted
    with conn:
        for contact_id in contact_ids:
            cursor = conn.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
            if cursor.rowcount == 0:
                raise NotFound

def search_by_name(conn, name):
    cursor = conn.execute(
        """
        SELECT contacts.*, groups.name AS group_name
        FROM contacts
        JOIN groups ON contacts.group_id = groups.id
        WHERE instr(casefold(contacts.name), ?) > 0
        ORDER BY contacts.id
        """,
        (name.casefold(),)
    )
    return cursor.fetchall()

def count_by_group(conn):
    cursor = conn.execute(
        """
        SELECT groups.name, COUNT(contacts.id) AS contact_count
        FROM groups
        LEFT JOIN contacts ON groups.id = contacts.group_id
        GROUP BY groups.id
ORDER BY groups.name
        """
    )
    return [tuple(row) for row in cursor.fetchall()]

def list_contacts(conn, group_id=None):
    if group_id is not None:
        cursor = conn.execute(
            """
            SELECT contacts.*, groups.name AS group_name
            FROM contacts
            JOIN groups ON contacts.group_id = groups.id
            WHERE contacts.group_id = ?
            ORDER BY contacts.id
            """,
            (group_id,)
        )
    else:
        cursor = conn.execute(
            """
            SELECT contacts.*, groups.name AS group_name
            FROM contacts
            JOIN groups ON contacts.group_id = groups.id
            ORDER BY contacts.id
            """
        )
    return cursor.fetchall()

def get_contact(conn, contact_id):
    cursor = conn.execute(
        "SELECT * FROM contacts WHERE id = ?",
        (contact_id,)
    )
    return cursor.fetchone()

def list_groups(conn):
    return conn.execute("SELECT id, name FROM groups ORDER BY name").fetchall()
