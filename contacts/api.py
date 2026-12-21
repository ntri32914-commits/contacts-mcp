from fastapi import Depends, FastAPI, Form, Request, HTTPException
from contextlib import asynccontextmanager
from pathlib import Path
from contacts.db import get_conn, init_db
from contacts.repository import add_group, add_contact, get_contact, list_contacts, update_phone, delete_contact, search_by_name, count_by_group
import os
from dotenv import load_dotenv
import secrets
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse
from typing import Annotated
import sqlite3
from pydantic import BaseModel, Field
from fastapi.security import HTTPBasic, HTTPBasicCredentials

load_dotenv()

DB_PATH = Path(__file__).parent.parent / "data" / "contacts.db"

@asynccontextmanager
async def lifespan(app: FastAPI):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = get_conn(DB_PATH)
    init_db(conn)
    if conn.execute("SELECT COUNT(*) FROM groups").fetchone()[0] == 0:
        family = add_group(conn, "Family")
        add_group(conn, "Job")
        add_contact(conn, "John Doe", "1234567890", family)
    conn.close()
    yield

app = FastAPI(title="Contacts API", lifespan=lifespan)

@app.middleware("http")
async def api_middleware(request: Request, call_next):
    if request.url.path.startswith("/api"):
        if not secrets.compare_digest(request.headers.get("authorization", "").encode(), f'Bearer {os.environ.get("API_TOKEN", "dev-token")}'.encode()):
            return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    return await call_next(request)

def get_db():
    conn = get_conn(DB_PATH)
    try:
        yield conn
    finally:
        conn.close()

Db = Annotated[sqlite3.Connection, Depends(get_db)]

@app.get("/api/groups")
def list_groups(conn: Db):
    cursor = count_by_group(conn)
    return [dict(group_name=group, contact_count=count) for group, count in cursor]

@app.get("/api/contacts")
def api_list_contacts(conn: Db, group_id: int = None):
    cursor = list_contacts(conn, group_id)
    return [dict(row) for row in cursor]

@app.get("/api/contacts/{contact_id}")
def api_get_contact(conn: Db, contact_id: int):
    row = get_contact(conn, contact_id)
    if not row:
        raise HTTPException(status_code=404, detail="Contact not found")
    return dict(row)

class ContactIn(BaseModel):
    name: str = Field(example="Jane Doe")
    phone: str = Field(example="0987654321", pattern=r"^\d{10}$")
    group_id: int = Field(example=1)

class PhoneIn(BaseModel):
    phone: str = Field(example="0987654321", pattern=r"^\d{10}$")

@app.post("/api/contacts", status_code=201)
def api_add_contact(conn: Db, contact: ContactIn):
    try:
        contact_id = add_contact(conn, contact.name, contact.phone, contact.group_id)
    except sqlite3.IntegrityError as e:
        if e.sqlite_errorname  == 'SQLITE_CONSTRAINT_FOREIGNKEY':
            raise HTTPException(status_code=404, detail="Group ID does not exist")
        raise HTTPException(status_code=409, detail= 'phone number already exists' if 'UNIQUE constraint failed: contacts.phone' in str(e) else str(e))
    return {"id": contact_id, "name": contact.name, "phone": contact.phone, "group_id": contact.group_id}

@app.patch("/api/contacts/{contact_id}")
def api_update_phone(conn: Db, contact_id: int, phone_in: PhoneIn):
    try:
        success = update_phone(conn, contact_id, phone_in.phone)
    except sqlite3.IntegrityError as e:
        raise HTTPException(status_code=409, detail="Phone number already exists")
    if not success:
        raise HTTPException(status_code=404, detail="Contact not found")
    return {"success": True}

@app.delete("/api/contacts/{contact_id}", status_code=204)
def api_delete_contact(conn: Db, contact_id: int):
    success = delete_contact(conn, contact_id)
    if not success:
        raise HTTPException(status_code=404, detail="Contact not found")

WEB_USER = os.environ.get("WEB_USER", "admin")
WEB_PASSWORD = os.environ.get("WEB_PASSWORD", "dev-password")

def check_passwork(cred: Annotated[HTTPBasicCredentials, Depends(HTTPBasic())]):
    right_user = secrets.compare_digest(cred.username, WEB_USER)
    right_pass = secrets.compare_digest(cred.password, WEB_PASSWORD)
    if not (right_user and right_pass):
        raise HTTPException(status_code=401, detail="Unauthorized", headers={"WWW-Authenticate": "Basic"})
    return cred.username

User = Annotated[str, Depends(check_passwork)]

@app.get("/", response_class=PlainTextResponse)
def home(conn: Db, user: User):
    list_con = [f'{row["id"]}: {row["name"]} ({row["phone"]})' for row in list_contacts(conn)]
    return f'hello {user}, here are the contacts:\n' + "\n".join(list_con)

@app.post('/contacts/{contact_id}/changephone')
def change_phone(contact_id: int, phone_in: Annotated[str, Form(pattern=r"^\d{10}$")], conn: Db, user: User):
    try:
        success = update_phone(conn, contact_id, phone_in)
    except sqlite3.IntegrityError as e:
        raise HTTPException(status_code=409, detail="Phone number already exists")
    if not success:
        raise HTTPException(status_code=404, detail="Contact not found")
    return RedirectResponse(url="/", status_code=303)