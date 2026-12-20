

def test_patient_cannot_access_admin_facilities(client, patient_auth_header):
    # Patient role gets 403 Forbidden
    response = client.get("/api/v1/admin/facilities", headers=patient_auth_header)
    assert response.status_code == 403
    assert "authorization required" in response.json()["detail"].lower()


def test_unauthenticated_cannot_access_admin(client):
    response = client.get("/api/v1/admin/facilities")
    assert response.status_code == 401


def test_admin_can_manage_facilities(client, admin_auth_header):
    # 1. Create facility
    payload = {
        "name": "Bhopal Memorial Hospital",
        "facility_type": "hospital",
        "address": "Bhopal Bypass Road, Karond",
        "locality": "Karond",
        "city": "Bhopal",
        "pincode": "462038",
        "latitude": 23.3105,
        "longitude": 77.4112,
        "phone": "+91-755-2742212",
        "emergency_capable": True,
        "capabilities": ["icu", "trauma", "ot", "24x7_pharmacy"],
        "affiliations": ["pmjay", "cghs"],
        "verified": True,
    }
    create_res = client.post("/api/v1/admin/facilities", json=payload, headers=admin_auth_header)
    assert create_res.status_code == 201
    facility = create_res.json()
    assert facility["name"] == "Bhopal Memorial Hospital"
    assert facility["emergency_capable"] is True
    fac_id = facility["id"]

    # 2. List facilities
    list_res = client.get("/api/v1/admin/facilities", headers=admin_auth_header)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # 3. Update facility
    update_res = client.put(
        f"/api/v1/admin/facilities/{fac_id}",
        json={"phone": "+91-755-2742299"},
        headers=admin_auth_header,
    )
    assert update_res.status_code == 200
    assert update_res.json()["phone"] == "+91-755-2742299"

    # 4. Check audit log
    audit_res = client.get("/api/v1/admin/audit-logs", headers=admin_auth_header)
    assert audit_res.status_code == 200
    logs = audit_res.json()
    assert any(log_entry["entity_type"] == "facility" and log_entry["action"] == "create" for log_entry in logs)


def test_admin_can_manage_services_and_prices(client, admin_auth_header):
    # 1. Create service
    svc_payload = {
        "code": "ORTHO-TKR",
        "category": "package",
        "name_en": "Total Knee Replacement",
        "name_hi": "टोटल नी रिप्लेसमेंट",
        "description_en": "Complete unilateral knee joint replacement package",
    }
    svc_res = client.post("/api/v1/admin/services", json=svc_payload, headers=admin_auth_header)
    assert svc_res.status_code == 201
    svc_id = svc_res.json()["id"]

    # 2. Create facility
    fac_res = client.post(
        "/api/v1/admin/facilities",
        json={
            "name": "Chirayu Health City",
            "facility_type": "hospital",
            "address": "Bhopal-Indore Highway, Bairagarh",
            "city": "Bhopal",
        },
        headers=admin_auth_header,
    )
    fac_id = fac_res.json()["id"]

    # 3. Create price record
    price_payload = {
        "facility_id": fac_id,
        "service_id": svc_id,
        "price_type": "package",
        "room_category": "semi_private",
        "lower_paise": 11000000,   # ₹1,10,000
        "typical_paise": 12500000, # ₹1,25,000
        "upper_paise": 14000000,   # ₹1,40,000
        "inclusions": ["implant", "surgeon_fees", "ot_charges", "3_days_stay", "routine_investigations"],
        "exclusions": ["special_consumables", "blood_products", "extended_icu"],
        "evidence_quality": "verified",
        "sample_count": 8,
    }
    price_res = client.post("/api/v1/admin/prices", json=price_payload, headers=admin_auth_header)
    assert price_res.status_code == 201
    assert price_res.json()["typical_paise"] == 12500000
