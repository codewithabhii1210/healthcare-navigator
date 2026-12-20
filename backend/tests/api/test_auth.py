

def test_healthcheck(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_csrf_endpoint(client):
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    assert "csrf_token" in response.json()
    assert "hcn_csrf" in response.cookies


def test_register_requires_terms_consent(client):
    payload = {
        "email": "newuser@example.com",
        "password": "Password123!",
        "terms_accepted": False,
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 400
    assert "consent" in response.json()["detail"].lower()


def test_register_success(client):
    payload = {
        "email": "newuser@example.com",
        "phone": "+919876543201",
        "password": "Password123!",
        "display_name": "Ramesh Kumar",
        "city": "Bhopal",
        "preferred_language": "hi",
        "terms_accepted": True,
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["role"] == "patient"
    assert data["profile"]["preferred_language"] == "hi"
    assert "hcn_session" in response.cookies


def test_register_duplicate_email_fails(client, test_patient):
    payload = {
        "email": test_patient.email,
        "password": "Password123!",
        "terms_accepted": True,
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


def test_login_success(client, test_patient):
    payload = {
        "email": test_patient.email,
        "password": "PatientPass123!",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    assert response.json()["id"] == test_patient.id
    assert "hcn_session" in response.cookies


def test_login_invalid_password_fails(client, test_patient):
    payload = {
        "email": test_patient.email,
        "password": "WrongPassword!",
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401


def test_get_me_authenticated(client, patient_auth_header, test_patient):
    response = client.get("/api/v1/auth/me", headers=patient_auth_header)
    assert response.status_code == 200
    assert response.json()["id"] == test_patient.id
    assert response.json()["role"] == "patient"


def test_get_me_unauthenticated_fails(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_update_profile(client, patient_auth_header):
    payload = {
        "display_name": "Updated Name",
        "age": 45,
        "locality": "Arera Colony",
        "pincode": "462016",
        "default_budget_paise": 3000000,  # ₹30,000
    }
    response = client.put("/api/v1/auth/profile", json=payload, headers=patient_auth_header)
    assert response.status_code == 200
    prof = response.json()["profile"]
    assert prof["display_name"] == "Updated Name"
    assert prof["age"] == 45
    assert prof["locality"] == "Arera Colony"
    assert prof["default_budget_paise"] == 3000000


def test_consent_tracking_and_account_deletion(client, patient_auth_header):
    # Record external speech consent
    res = client.post(
        "/api/v1/auth/consent",
        json={"consent_type": "external_speech", "granted": True},
        headers=patient_auth_header,
    )
    assert res.status_code == 200
    assert res.json()["granted"] is True

    # Revoke external speech consent
    res2 = client.post(
        "/api/v1/auth/consent",
        json={"consent_type": "external_speech", "granted": False},
        headers=patient_auth_header,
    )
    assert res2.status_code == 200
    assert res2.json()["granted"] is False

    # Delete account (consent withdrawal)
    del_res = client.delete("/api/v1/auth/account", headers=patient_auth_header)
    assert del_res.status_code == 200

    # User no longer exists
    check = client.get("/api/v1/auth/me", headers=patient_auth_header)
    assert check.status_code == 401
