import pytest
from app.models.user import User, PatientProfile
from app.core.security import hash_password, create_session_token


@pytest.fixture
def patient_b(db_session):
    user = User(
        email="patient_b@example.com",
        phone="+919876599999",
        hashed_password=hash_password("PatientBPass123!"),
        role="patient",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    profile = PatientProfile(user_id=user.id, display_name="Patient B", city="Bhopal")
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def patient_b_auth_header(patient_b):
    token = create_session_token(patient_b.id, patient_b.role)
    return {"Authorization": f"Bearer {token}"}


def test_patient_cannot_call_admin_endpoints(client, patient_auth_header):
    # Patient gets 403 Forbidden on all admin endpoints
    res1 = client.get("/api/v1/admin/facilities", headers=patient_auth_header)
    assert res1.status_code == 403

    res2 = client.get("/api/v1/admin/reliability/queue", headers=patient_auth_header)
    assert res2.status_code == 403

    res3 = client.post("/api/v1/admin/sources/osm_facilities/refresh", headers=patient_auth_header)
    assert res3.status_code == 403


def test_unauthenticated_cannot_access_profile(client):
    res = client.get("/api/v1/auth/me")
    assert res.status_code == 401


def test_patient_a_cannot_read_patient_b_data(client, patient_auth_header, patient_b_auth_header):
    # Patient B fetches profile
    me_b = client.get("/api/v1/auth/me", headers=patient_b_auth_header)
    assert me_b.status_code == 200
    assert me_b.json()["email"] == "patient_b@example.com"

    # Patient A fetches profile
    me_a = client.get("/api/v1/auth/me", headers=patient_auth_header)
    assert me_a.status_code == 200
    assert me_a.json()["email"] == "patient@example.com"
    # Never leaks B's details to A
    assert me_a.json()["id"] != me_b.json()["id"]


def test_consent_withdrawal_and_account_deletion(client, patient_auth_header):
    del_res = client.delete("/api/v1/auth/account", headers=patient_auth_header)
    assert del_res.status_code == 200
    assert "permanently removed" in del_res.json()["message"]

    # Session token now invalid
    check_res = client.get("/api/v1/auth/me", headers=patient_auth_header)
    assert check_res.status_code == 401
