import sqlite3
from contacts.repository import add_group, add_contact, update_phone, delete_contact, search_by_name, count_by_group
from contacts.db import get_conn, init_db
from contacts.errors import DuplicatePhone, GroupNotFound, NotFound

conn = get_conn()
init_db(conn)

family_id = add_group(conn, "Family")
john_id = add_contact(conn, "John Doe", "1234567890", family_id)

bad_contact = [
    ('Jane Doe', '12345', family_id),  # Invalid phone number
    ('Bob Smith', 'abcdefghij', family_id),  # Non-numeric phone number
    ('Alice Johnson', '1234567890', family_id),  # Duplicate phone number
    ('Charlie Brown', '0987654321', 999)  # Non-existent group_id
]

for name, phone, group_id in bad_contact:
    try:
        add_contact(conn, name, phone, group_id)
    except (sqlite3.IntegrityError, DuplicatePhone, GroupNotFound) as e:
        print(f"Failed to add contact {name} with phone {phone}: {e!r}")

try:
    update_phone(conn, john_id, "0987654321")
    print(f"Updated John's phone number successfully.")
    search_results = search_by_name(conn, "John")
    print(f"Search results for 'John': {[dict(row) for row in search_results]}")
except NotFound:
    print("Failed to update John's phone number.")

delete_contact(conn, john_id)
print(f"Deleted John Doe successfully.")
group_counts = count_by_group(conn)
print(f"Contact counts by group: {group_counts}")