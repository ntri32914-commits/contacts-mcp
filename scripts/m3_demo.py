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
        print("    red text:", error)
    for row in re.findall(r"<tr>\s*<td.*?</tr>", html, re.S):
        print("   ", " | ".join(re.findall(r"<td[^>]*>([^\n]+?)</td>", row)))


with TestClient(api.app) as client:
    def post(label, url, **data):
        response = client.post(url, data=data, auth=WEB_AUTH, follow_redirects=False)
        show(label, response)
        show_page(client, response.headers["location"])

    show("Open / without login", client.get("/"))
    show("Open / with login", client.get("/", auth=WEB_AUTH))
    show_page(client)

    post("Add Binh, valid", "/contacts", name="Binh", phone="0912345678", group_id=2)
    post("Add phone 090123", "/contacts", name="Em", phone="090123", group_id=1)
    post("Add to group 99", "/contacts", name="Giang", phone="0999999999", group_id=99)
    post("Change Binh to John's phone", "/contacts/2/changephone", phone_in="1234567890")
    post("Change John's phone, valid", "/contacts/1/changephone", phone_in="0944444444")

    print("Filter by group Job")
    show_page(client, "/?group_id=2")

    post("Add name <b>An</b>", "/contacts", name="<b>An</b>", phone="0922222222", group_id=1)

    show("Change Binh's phone by API", client.patch("/api/contacts/2", headers=TOKEN, json={"phone": "0933333333"}))
    show_page(client)

    post("Delete John", "/contacts/1/delete")
    post("Delete John again", "/contacts/1/delete")
