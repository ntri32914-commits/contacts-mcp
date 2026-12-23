import os
import secrets
import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI,  HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from contacts import deps
from contacts.db import get_conn, init_db
from contacts.deps import Db
from contacts.repository import add_group, add_contact, get_contact, list_contacts, update_phone, delete_contact, count_by_group
from contacts.web import router as web_router
@asynccontextmanager
async def lifespan(app: FastAPI):
    deps.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = get_conn(deps.DB_PATH)
    init_db(conn)
    if conn.execute("SELECT COUNT(*) FROM groups").fetchone()[0] == 0:
        family = add_group(conn, "Family")
        add_group(conn, "Job")
        add_contact(conn, "John Doe", "1234567890", family)
    conn.close()
    yield

app = FastAPI(title="Contacts API", lifespan=lifespan)
app.include_router(web_router)

@app.middleware("http")
async def api_middleware(request: Request, call_next):
    if request.url.path.startswith("/api"):
        if not secrets.compare_digest(request.headers.get("authorization", "").encode(), f'Bearer {os.environ.get("API_TOKEN", "dev-token")}'.encode()):
            return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    return await call_next(request)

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

