import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

os.environ.setdefault("DATABASE_PATH", "data/test_monitoring.db")
os.environ.setdefault("API_KEY", "test-api-key")

import pytest
from fastapi.testclient import TestClient

from app.db import get_conn, init_db
from app.main import app


@pytest.fixture(autouse=True)
def clean_db():
    init_db()
    with get_conn() as conn:
        conn.execute("DELETE FROM heartbeats")
        conn.execute("DELETE FROM services")
        conn.commit()
    yield


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def api_key_headers():
    return {"X-API-Key": os.environ["API_KEY"]}
