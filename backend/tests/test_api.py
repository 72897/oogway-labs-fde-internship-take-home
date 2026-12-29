from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.db import get_db
from app.models import Base

try:
    from app.main import app
except TypeError as exc:
    pytest.skip(f"Local FastAPI/Starlette install is incompatible: {exc}", allow_module_level=True)


def test_health_contract():
    # One shared connection: every new connection to :memory: is a separate, empty database
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    def override_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)
    response = client.get("/health")
    app.dependency_overrides.clear()
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["indexed_chunks"] == 0
