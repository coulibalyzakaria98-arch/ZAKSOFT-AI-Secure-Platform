import os
from pathlib import Path

# Point the app at a dedicated test database before app.main (and its
# transitive import of app.database.connection) ever gets imported —
# Settings/engine are built once at import time from this env var.
_TEST_DB_PATH = Path(__file__).resolve().parent.parent / "test_zaksoft.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"
os.environ.setdefault("SECRET_KEY", "test-secret-key")

if _TEST_DB_PATH.exists():
    _TEST_DB_PATH.unlink()

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.rate_limit import limiter
from app.services import scan_jobs


@pytest.fixture(autouse=True)
def _reset_state():
    limiter.reset()
    scan_jobs._jobs.clear()
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
