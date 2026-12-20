import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Ensure test DB
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["APP_DEBUG"] = "true"

from app.core.database import Base, get_db
from app.main import app
from app.models.user import User, PatientProfile
from app.core.security import hash_password, create_session_token

# StaticPool ensures the in-memory SQLite database stays across connections
test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def test_patient(db_session):
    user = User(
        email="patient@example.com",
        phone="+919876543210",
        hashed_password=hash_password("PatientPass123!"),
        role="patient",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    profile = PatientProfile(
        user_id=user.id,
        display_name="Test Patient",
        city="Bhopal",
        preferred_language="en",
    )
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture(scope="function")
def test_admin(db_session):
    user = User(
        email="admin@example.com",
        phone="+919876543299",
        hashed_password=hash_password("AdminPass123!"),
        role="admin",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    profile = PatientProfile(
        user_id=user.id,
        display_name="Test Admin",
        city="Bhopal",
        preferred_language="en",
    )
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture(scope="function")
def patient_auth_header(test_patient):
    token = create_session_token(test_patient.id, test_patient.role)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def admin_auth_header(test_admin):
    token = create_session_token(test_admin.id, test_admin.role)
    return {"Authorization": f"Bearer {token}"}
