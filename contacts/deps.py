import os
import secrets
import sqlite3
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from contacts.db import get_conn

load_dotenv()

DB_PATH = Path(__file__).parent.parent / "data" / "contacts.db"
WEB_USER = os.environ.get("WEB_USER", "admin")
WEB_PASSWORD = os.environ.get("WEB_PASSWORD", "dev-password")


def get_db():
    conn = get_conn(DB_PATH)
    try:
        yield conn
    finally:
        conn.close()


Db = Annotated[sqlite3.Connection, Depends(get_db)]


def check_password(cred: Annotated[HTTPBasicCredentials, Depends(HTTPBasic())]):
    right_user = secrets.compare_digest(cred.username.encode(), WEB_USER.encode())
    right_pass = secrets.compare_digest(cred.password.encode(), WEB_PASSWORD.encode())
    if not (right_user and right_pass):
        raise HTTPException(status_code=401, detail="Unauthorized", headers={"WWW-Authenticate": "Basic"})
    return cred.username


User = Annotated[str, Depends(check_password)]
