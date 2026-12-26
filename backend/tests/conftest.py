import os
import sys

import pytest

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Ensure app importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("ENVIRONMENT", "testing")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("COOKIE_SECURE", "false")

from app.core.config import load_settings
import app.core.config as cfg_mod

cfg_mod.settings = load_settings()

from app.core.database import Base, get_db
from app.main import app

# Rebuild engine for in-memory test DB
test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    future=True,
)
from sqlalchemy import event


@event.listens_for(test_engine, "connect")
def _fk(conn, _):
    c = conn.cursor()
    c.execute("PRAGMA foreign_keys=ON")
    c.close()


TestingSessionLocal = sessionmaker(
    bind=test_engine, autocommit=False, autoflush=False, expire_on_commit=False
)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(autouse=True)
def _reset_global_state():
    import app.core.config as cfg_mod
    from app.core import rate_limiter as rl

    os.environ.setdefault("ENVIRONMENT", "testing")
    os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
    os.environ.pop("REDIS_URL", None)
    cfg_mod.settings = cfg_mod.load_settings()
    rl.reset_rate_limiter()
    yield
    rl.reset_rate_limiter()


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
