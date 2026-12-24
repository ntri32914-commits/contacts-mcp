import pytest

from contacts import deps

TOKEN = {"Authorization": "Bearer test-token"}
WEB_AUTH = (deps.WEB_USER, deps.WEB_PASSWORD)
JOHN_PHONE = "1234567890"


def contact(phone, group_id=2):
    return {"name": "Binh", "phone": phone, "group_id": group_id}


# 11 independent cases: each row is its own test with a fresh DB
@pytest.mark.parametrize("method, url, options, status", [
    ("GET", "/api/contacts", {}, 401),                                                         # no token
    ("GET", "/api/groups", {"headers": TOKEN}, 200),
    ("POST", "/api/contacts", {"headers": TOKEN, "json": contact("0912345678")}, 201),
    ("POST", "/api/contacts", {"headers": TOKEN, "json": contact(JOHN_PHONE)}, 409),           # duplicate phone
    ("POST", "/api/contacts", {"headers": TOKEN, "json": contact("090123")}, 422),             # invalid phone
    ("POST", "/api/contacts", {"headers": TOKEN, "json": contact("0912345678", 99)}, 404),     # missing group
    ("GET", "/api/contacts?group_id=2", {"headers": TOKEN}, 200),
    ("GET", "/api/contacts/999", {"headers": TOKEN}, 404),
    ("DELETE", "/api/contacts/1", {"headers": TOKEN}, 204),
    ("POST", "/contacts/1/changephone", {"data": {"phone_in": "0944444444"}}, 401),            # no password
    ("POST", "/contacts/1/changephone", {"data": {"phone_in": "0944444444"}, "auth": WEB_AUTH}, 303),
])
def test_status_code(client, method, url, options, status):
    response = client.request(method, url, follow_redirects=False, **options)
    assert response.status_code == status


# Steps that depend on each other must be in the same test
def test_create_then_update(client):
    response = client.post("/api/contacts", headers=TOKEN, json=contact("0912345678"))
    assert response.status_code == 201
    url = f"/api/contacts/{response.json()['id']}"

    assert client.patch(url, headers=TOKEN, json={"phone": "0933333333"}).status_code == 200
    assert client.patch(url, headers=TOKEN, json={"phone": JOHN_PHONE}).status_code == 409
    assert client.get(url, headers=TOKEN).json()["phone"] == "0933333333"   # rejected, so the phone is unchanged


def test_delete_twice(client):
    assert client.delete("/api/contacts/1", headers=TOKEN).status_code == 204
    assert client.delete("/api/contacts/1", headers=TOKEN).status_code == 404
