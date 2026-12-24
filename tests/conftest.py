import pytest
from fastapi.testclient import TestClient

from contacts import api, deps
from contacts.db import get_conn, init_db
from contacts.repository import add_contact, add_group


@pytest.fixture
def conn():
    c = get_conn()                               # in-memory DB, real data is untouched
    init_db(c)
    family = add_group(c, "Family")              # group id 1
    add_group(c, "Job")                          # group id 2
    add_contact(c, "An", "0911111111", family)   # contact id 1
    yield c                                      # hand c to the test
    c.close()                                    # clean up after the test


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(deps, "DB_PATH", tmp_path / "test.db")   # the app uses a temporary DB file
    monkeypatch.setenv("API_TOKEN", "test-token")
    with TestClient(api.app) as c:   # "with" runs lifespan: creates Family, Job and John (id 1)
        yield c
