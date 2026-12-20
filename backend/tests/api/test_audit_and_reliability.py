import pytest
from imports.osm_importer import import_osm_facilities
from imports.cghs_pmjay_importer import seed_specialties_and_services, import_cghs_and_pmjay_schemes
from imports.provider_tariff_importer import import_provider_tariffs
from app.models.pricing import PriceRecord
from app.models.estimate import Estimate


@pytest.fixture(autouse=True)
def setup_data(db_session):
    seed_specialties_and_services(db_session)
    import_osm_facilities(db_session, force_snapshot=True)
    import_cghs_and_pmjay_schemes(db_session)
    import_provider_tariffs(db_session)


def test_plan_task_crud_and_reminder_deduplication(client):
    # 1. Create a plan first
    fac_res = client.get("/api/v1/facilities/search?service_code=ORTHO-TKR")
    chirayu = next(f for f in fac_res.json() if "Chirayu" in f["name"])

    case_id = "CASE-AUDIT-TASK-1"
    est_res = client.post(
        "/api/v1/estimates/calculate",
        json={"case_id": case_id, "service_code": "ORTHO-TKR", "facility_id": chirayu["id"], "room_category": "general"},
    )
    est_id = est_res.json()["id"]

    save_res = client.post(
        "/api/v1/plans/save",
        json={"case_id": case_id, "accepted_estimate_id": est_id, "budget_paise": 3000000},
    )
    assert save_res.status_code == 200, f"save plan failed: {save_res.text}"

    # 2. Add custom task
    task_res = client.post(
        f"/api/v1/plans/{case_id}/tasks",
        json={
            "title_en": "Obtain past medical records",
            "title_hi": "पुराने मेडिकल रिकॉर्ड प्राप्त करें",
            "task_type": "reminder",
            "scheduled_date": "2026-12-25",
            "reminder_time": "2026-12-24T09:00:00",
            "notes": "X-rays from 2024",
            "estimated_paise": 0,
        },
    )
    assert task_res.status_code == 200, f"task error: {task_res.json()}"
    task_id = task_res.json()["id"]

    # 3. Update task status
    update_res = client.put(
        f"/api/v1/plans/{case_id}/tasks/{task_id}",
        json={"status": "completed", "notes": "Records collected"},
    )
    assert update_res.status_code == 200
    assert update_res.json()["status"] == "completed"

    # 4. Trigger reminders - check deduplication
    rem1 = client.post(f"/api/v1/plans/{case_id}/reminders/trigger")
    assert rem1.status_code == 200
    # Next trigger on same case returns 0 new triggers
    rem2 = client.post(f"/api/v1/plans/{case_id}/reminders/trigger")
    assert rem2.status_code == 200
    assert rem2.json()["triggered_count"] == 0, "Reminders must not trigger duplicate notifications"


def test_bill_audit_duplicate_detection_and_idempotent_reconciliation(client):
    # Create plan
    fac_res = client.get("/api/v1/facilities/search?service_code=ORTHO-TKR")
    chirayu = next(f for f in fac_res.json() if "Chirayu" in f["name"])
    case_id = "CASE-BILL-AUDIT-1"
    est_res = client.post(
        "/api/v1/estimates/calculate",
        json={"case_id": case_id, "service_code": "ORTHO-TKR", "facility_id": chirayu["id"], "room_category": "general"},
    )
    est_id = est_res.json()["id"]
    save_res = client.post("/api/v1/plans/save", json={"case_id": case_id, "accepted_estimate_id": est_id, "budget_paise": 3000000})
    assert save_res.status_code == 200, f"save plan failed: {save_res.text}"

    # Bill payload with a duplicate line on same date, and an included package line (routine diagnostics)
    bill_payload = {
        "raw_bill_number": "INV-2026-9901",
        "bill_date": "2026-12-20",
        "items": [
            {"item_name": "Operating Room Charges", "quantity": 1, "rate_paise": 1500000, "total_paise": 1500000},
            {"item_name": "Implant Component", "quantity": 1, "rate_paise": 900000, "total_paise": 900000},
            {"item_name": "Routine Diagnostics", "quantity": 1, "rate_paise": 200000, "total_paise": 200000},  # Included in package!
            {"item_name": "Post-op Dressing", "item_date": "2026-12-20", "quantity": 1, "rate_paise": 50000, "total_paise": 50000},
            {"item_name": "Post-op Dressing", "item_date": "2026-12-20", "quantity": 1, "rate_paise": 50000, "total_paise": 50000},  # Duplicate line!
        ],
    }

    audit_res = client.post(f"/api/v1/plans/{case_id}/bills/audit", json=bill_payload)
    assert audit_res.status_code == 200
    audit_data = audit_res.json()
    assert len(audit_data["flags"]) >= 1

    # Check that flagged item contains polite question for desk
    duplicate_item = next(i for i in audit_data["items"] if i["flag_type"] == "possible_duplicate")
    assert duplicate_item is not None
    assert "question_for_desk" in duplicate_item
    assert "Duplicated billing line" in duplicate_item["flag_explanation"] or "multiple times" in duplicate_item["flag_explanation"]

    # Dismiss one legitimate repeat item
    dismiss_res = client.put(f"/api/v1/bills/items/{duplicate_item['id']}/dismiss")
    assert dismiss_res.status_code == 200

    # Idempotent reconciliation into active plan
    rec1 = client.post(f"/api/v1/bills/{audit_data['id']}/reconcile")
    assert rec1.status_code == 200
    expense_1 = rec1.json()["actual_expenses_paise"]

    # Reconcile again on retry
    rec2 = client.post(f"/api/v1/bills/{audit_data['id']}/reconcile")
    assert rec2.status_code == 200
    expense_2 = rec2.json()["actual_expenses_paise"]
    assert expense_1 == expense_2, "Approved expenses must be counted exactly once on retry"


def test_admin_data_reliability_and_historical_immutability(client, admin_auth_header, db_session):
    # 1. Scan reliability queue
    q_res = client.get("/api/v1/admin/reliability/queue", headers=admin_auth_header)
    assert q_res.status_code == 200

    # 2. Add an inverted price to test detector
    bad_price = PriceRecord(
        facility_id=1,
        service_id=1,
        price_type="package",
        room_category="general",
        lower_paise=5000000,
        typical_paise=2000000,  # Lower > Typical (Anomaly!)
        upper_paise=3000000,
        inclusions=[],
        exclusions=[],
        possible_extras=[],
        is_active=True,
    )
    db_session.add(bad_price)
    db_session.commit()

    q_res2 = client.get("/api/v1/admin/reliability/queue", headers=admin_auth_header)
    anomalies = q_res2.json()
    assert any(a["type"] == "implausible_price_inversion" for a in anomalies)

    # 3. Reject the bad price via admin review
    rev_res = client.post(
        "/api/v1/admin/reliability/review",
        json={"entity_type": "price", "entity_id": bad_price.id, "action": "reject"},
        headers=admin_auth_header,
    )
    assert rev_res.status_code == 200

    # Check that price is now inactive
    db_session.refresh(bad_price)
    assert bad_price.is_active is False

    # 4. Historical estimate immutability check
    # Create an initial estimate
    case_id = "CASE-IMMUTABLE-1"
    est_res = client.post(
        "/api/v1/estimates/calculate",
        json={"case_id": case_id, "service_code": "ORTHO-TKR", "facility_id": 1, "room_category": "general"},
    )
    saved_gross = est_res.json()["gross_paise"]
    est_id = est_res.json()["id"]

    # Now admin changes the active price in catalog
    original_price = db_session.query(PriceRecord).filter(PriceRecord.facility_id == 1, PriceRecord.is_active.is_(True)).first()
    client.put(
        f"/api/v1/admin/prices/{original_price.id}",
        json={"typical_paise": original_price.typical_paise + 500000},
        headers=admin_auth_header,
    )

    # Historical estimate in database MUST NOT CHANGE
    historical_est = db_session.query(Estimate).filter(Estimate.id == est_id).first()
    assert historical_est.gross_paise == saved_gross, "Published price update must not mutate historical saved estimates"
