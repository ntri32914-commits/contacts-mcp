import os
from fastapi.testclient import TestClient
from contacts import api, deps

deps.DB_PATH = deps.DB_PATH.parent / "demo.db"
deps.DB_PATH.unlink(missing_ok=True)

TOKEN = {"Authorization": f'Bearer {os.environ.get('API_TOKEN', 'dev-token')}'}
WEB_AUTH = (deps.WEB_USER, deps.WEB_PASSWORD)
def show(label, response):
    print(f'{label:<32} {response.status_code}')

with TestClient(api.app) as client:
    show("GET /api/contacts no token", client.get("/api/contacts"))
    show("GET /api/groups", client.get("/api/groups", headers=TOKEN))

    r = client.post("/api/contacts", headers=TOKEN,
                    json={"name": "Binh", "phone": "0912345678", "group_id": 2})
    show("POST Binh valid", r)
    binh_id = r.json()["id"]

    show("POST duplicate John's phone", client.post("/api/contacts", headers=TOKEN,
         json={"name": "Dung", "phone": "1234567890", "group_id": 1}))
    show("POST phone 090123", client.post("/api/contacts", headers=TOKEN,
         json={"name": "Em", "phone": "090123", "group_id": 1}))
    show("POST group_id 99", client.post("/api/contacts", headers=TOKEN,
         json={"name": "Giang", "phone": "0999999999", "group_id": 99}))

    show("GET /api/contacts?group_id=2", client.get("/api/contacts", headers=TOKEN, params={"group_id": 2}))
    show("GET /api/contacts/999", client.get("/api/contacts/999", headers=TOKEN))

    show("PATCH Binh's phone", client.patch(f"/api/contacts/{binh_id}", headers=TOKEN,
         json={"phone": "0933333333"}))
    show("PATCH Binh to John's phone", client.patch(f"/api/contacts/{binh_id}", headers=TOKEN,
         json={"phone": "1234567890"}))

    show("DELETE John", client.delete("/api/contacts/1", headers=TOKEN))
    show("DELETE John again", client.delete("/api/contacts/1", headers=TOKEN))

    show("Form no password", client.post(f"/contacts/{binh_id}/changephone",
         data={"phone_in": "0944444444"}, follow_redirects=False))
    show("Form with password", client.post(f"/contacts/{binh_id}/changephone",
         data={"phone_in": "0944444444"}, auth=WEB_AUTH, follow_redirects=False))

    # Thêm ngoài đề: kiểm tra trang chủ
    show("GET / no password", client.get("/"))
    r = client.get("/", auth=WEB_AUTH)
    show("GET / with password", r)
    print(r.text)
