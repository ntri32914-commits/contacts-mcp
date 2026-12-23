import os
import re
from fastapi.testclient import TestClient
from contacts import api, deps

deps.DB_PATH = deps.DB_PATH.parent / "demo.db"
deps.DB_PATH.unlink(missing_ok=True)

TOKEN = {"Authorization": f'Bearer {os.environ.get("API_TOKEN", "dev-token")}'}
WEB_AUTH = (deps.WEB_USER, deps.WEB_PASSWORD)


def show(label, response):
    print(f'{label:<28} {response.status_code} {response.headers.get("location", "")}')


def show_page(client, url="/"):
    html = client.get(url, auth=WEB_AUTH).text
    for error in re.findall(r'color: red">(.*?)<', html):
        print("    chữ đỏ:", error)
    for row in re.findall(r"<tr>\s*<td.*?</tr>", html, re.S):
        print("   ", " | ".join(re.findall(r"<td[^>]*>([^\n]+?)</td>", row)))


with TestClient(api.app) as client:
    def post(label, url, **data):
        response = client.post(url, data=data, auth=WEB_AUTH, follow_redirects=False)
        show(label, response)
        show_page(client, response.headers["location"])

    show("Mở / không đăng nhập", client.get("/"))
    show("Mở / có đăng nhập", client.get("/", auth=WEB_AUTH))
    show_page(client)

    post("Thêm Binh hợp lệ", "/contacts", name="Binh", phone="0912345678", group_id=2)
    post("Thêm SĐT 090123", "/contacts", name="Em", phone="090123", group_id=1)
    post("Thêm nhóm 99", "/contacts", name="Giang", phone="0999999999", group_id=99)
    post("Đổi SĐT Binh trùng John", "/contacts/2/changephone", phone_in="1234567890")
    post("Đổi SĐT John hợp lệ", "/contacts/1/changephone", phone_in="0944444444")

    print("Lọc nhóm Job")
    show_page(client, "/?group_id=2")

    post("Thêm tên <b>An</b>", "/contacts", name="<b>An</b>", phone="0922222222", group_id=1)

    show("Đổi SĐT Binh bằng API", client.patch("/api/contacts/2", headers=TOKEN, json={"phone": "0933333333"}))
    show_page(client)

    post("Xóa John", "/contacts/1/delete")
    post("Xóa John lần nữa", "/contacts/1/delete")
