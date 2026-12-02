import os
import tempfile
from pathlib import Path

os.environ["DATABASE_URL"] = f"sqlite:///{(Path(tempfile.gettempdir()) / 'stock_agent_lab_test.db').as_posix()}"
os.environ["PARQUET_DATA_DIR"] = str(Path(tempfile.gettempdir()) / "stock_agent_lab_parquet")

import pytest
from fastapi.testclient import TestClient
from app.infrastructure.db import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine)
    app.state.feature_frame = None; app.state.last_collection = None
    yield


@pytest.fixture
def client():
    with TestClient(app) as value: yield value

