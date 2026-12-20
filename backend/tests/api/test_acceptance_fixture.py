import pytest
from imports.osm_importer import import_osm_facilities
from imports.cghs_pmjay_importer import seed_specialties_and_services, import_cghs_and_pmjay_schemes
from imports.provider_tariff_importer import import_provider_tariffs
from app.models.facility import Facility


@pytest.fixture(autouse=True)
def setup_acceptance_data(db_session):
    seed_specialties_and_services(db_session)
    import_osm_facilities(db_session, force_snapshot=True)
    import_cghs_and_pmjay_schemes(db_session)
    import_provider_tariffs(db_session)


def test_hackathon_acceptance_fixture_and_bill_comparison(client, db_session):
    """
    Acceptance Test Specification:
    - Target Budget: ₹30,000 (3000000 paise)
    - Base Package (including routine diagnostics): ₹24,000 (2400000 paise)
    - Post-discharge Medicines: ₹2,000 (200000 paise)
    - Post-op Follow-up: ₹1,000 (100000 paise)
    - Gross Typical Estimate: ₹27,000 (2700000 paise)
    - Coverage Unknown: retain ₹27,000 unadjusted figure
    - Scheme Benefit Scenario: possible ₹5,000 eligible benefit gives separate ₹22,000 scenario
    - Actual Gross Bill: ₹29,000 (2900000 paise)
    - Comparison: ₹29,000 actual gross bill is compared against ₹27,000 gross estimate (₹2,000 above estimate)
    - Rule: NEVER compare gross actuals to net estimates.
    """
    chirayu = db_session.query(Facility).filter(Facility.name.ilike("%Chirayu%")).first()
    assert chirayu is not None

    case_id = "CASE-ACCEPTANCE-FIXTURE"

    # Step 1: Calculate estimate with Coverage Unknown
    est_res_unadjusted = client.post(
        "/api/v1/estimates/calculate",
        json={
            "case_id": case_id,
            "service_code": "ORTHO-TKR",
            "facility_id": chirayu.id,
            "room_category": "general",
            "budget_paise": 3000000,
            # No scheme provided -> Coverage Unknown
        },
    )
    assert est_res_unadjusted.status_code == 200
    est1 = est_res_unadjusted.json()

    assert est1["gross_paise"] == 2700000, "Gross typical cost must be exactly ₹27,000"
    assert est1["scheme_benefit_paise"] == 0, "Coverage unknown must not deduct hypothetical benefits"
    assert est1["net_out_of_pocket_paise"] == 2700000, "Unadjusted figure of ₹27,000 must be retained"
    assert est1["breakdown"]["package_base_paise"] == 2400000, "Base package is ₹24,000"
    assert est1["breakdown"]["diagnostics_included_in_package"] is True, "Diagnostics included in package"
    assert est1["breakdown"]["medicines_paise"] == 200000, "Medicines extra is ₹2,000"
    assert est1["breakdown"]["followup_paise"] == 100000, "Follow-up extra is ₹1,000"

    # Step 2: Separate scenario with PM-JAY Scheme
    est_res_pmjay = client.post(
        "/api/v1/estimates/calculate",
        json={
            "case_id": case_id,
            "service_code": "ORTHO-TKR",
            "facility_id": chirayu.id,
            "room_category": "general",
            "scheme_code": "PMJAY",
            "budget_paise": 3000000,
        },
    )
    assert est_res_pmjay.status_code == 200
    est2 = est_res_pmjay.json()

    assert est2["gross_paise"] == 2700000
    assert est2["scheme_benefit_paise"] == 500000, "Eligible benefit is ₹5,000"
    assert est2["net_out_of_pocket_paise"] == 2200000, "Separate scenario out-of-pocket is ₹22,000"

    # Step 3: Save Plan based on the estimate
    save_res = client.post(
        "/api/v1/plans/save",
        json={"case_id": case_id, "accepted_estimate_id": est1["id"], "budget_paise": 3000000},
    )
    assert save_res.status_code == 200

    # Step 4: Medical bill audit with ₹29,000 actual gross charges
    actual_gross_items = [
        {"item_name": "Knee Replacement Package", "quantity": 1, "rate_paise": 2400000, "total_paise": 2400000},
        {"item_name": "Post-discharge Medicines", "quantity": 1, "rate_paise": 300000, "total_paise": 300000},   # ₹3,000 (was estimated ₹2,000)
        {"item_name": "Post-op Follow-up & Physio", "quantity": 1, "rate_paise": 200000, "total_paise": 200000}, # ₹2,000 (was estimated ₹1,000)
    ]
    # Total actual gross bill: 24,000 + 3,000 + 2,000 = ₹29,000 (2900000 paise)
    bill_audit_res = client.post(
        f"/api/v1/plans/{case_id}/bills/audit",
        json={"raw_bill_number": "ACTUAL-BILL-001", "items": actual_gross_items},
    )
    assert bill_audit_res.status_code == 200
    audit = bill_audit_res.json()
    assert audit["total_claimed_paise"] == 2900000, "Actual gross bill is ₹29,000"

    # Step 5: Validate Comparison Rule: Gross actual vs Gross estimate
    actual_gross_paise = audit["total_claimed_paise"]
    estimated_gross_paise = est1["gross_paise"]
    gross_discrepancy_paise = actual_gross_paise - estimated_gross_paise

    assert gross_discrepancy_paise == 200000, "A ₹29,000 actual gross bill is exactly ₹2,000 above the ₹27,000 gross estimate"

    # Confirm we never compare gross actual to net estimate
    net_estimate_pmjay_paise = est2["net_out_of_pocket_paise"]
    assert actual_gross_paise != net_estimate_pmjay_paise
    assert actual_gross_paise - net_estimate_pmjay_paise != gross_discrepancy_paise
