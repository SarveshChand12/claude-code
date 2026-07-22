import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app
from auth import hash_password
from models import User, UserRole

TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def db_session():
    """Fresh in-memory schema per test -- fast, and nothing leaks between tests."""
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def supervisor(db_session):
    user = User(
        email="supervisor@uni.ac.fj",
        full_name="Test Supervisor",
        hashed_password=hash_password("supervisorpw"),
        role=UserRole.supervisor,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def supervisor_headers(client, supervisor):
    resp = client.post("/api/auth/login", json={"email": supervisor.email, "password": "supervisorpw"})
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def invite_student(client, headers, **overrides):
    """Create a student via the real invite endpoint -- returns the invite
    response (email/temporary_password) so callers can log the student in."""
    payload = {
        "full_name": "Test Student",
        "program": "PhD",
        "mode": "full_time",
        "start_date": "2026-01-01",
        "meeting_frequency_weeks": 2,
    }
    payload.update(overrides)
    resp = client.post("/api/students/invite", json=payload, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.fixture()
def student_headers(client, supervisor_headers):
    invite = invite_student(client, supervisor_headers)
    resp = client.post(
        "/api/auth/login",
        json={"email": invite["email"], "password": invite["temporary_password"]},
    )
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, invite
