def add_group(conn, name):
    with conn:
        cursor = conn.execute("INSERT INTO groups (name) VALUES (?)", (name,))
    return cursor.lastrowid 

def add_contact(conn, name, phone, group_id):
    with conn:
        cursor = conn.execute(
            "INSERT INTO contacts (name, phone, group_id) VALUES (?, ?, ?)",
            (name, phone, group_id)
        )
    return cursor.lastrowid

def update_phone(conn, contact_id, new_phone):
    with conn:
        cursor = conn.execute(
            "UPDATE contacts SET phone = ? WHERE id = ?",
            (new_phone, contact_id)
        )
    return cursor.rowcount > 0

def delete_contact(conn, contact_id):
    with conn:
        cursor = conn.execute(
            "DELETE FROM contacts WHERE id = ?",
            (contact_id,)
        )
    return cursor.rowcount > 0

def search_by_name(conn, name):
    cursor = conn.execute(
        "SELECT * FROM contacts WHERE name LIKE ?",
        (f"%{name}%",)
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