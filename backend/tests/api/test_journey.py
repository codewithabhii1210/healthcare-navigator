import pytest
from imports.osm_importer import import_osm_facilities
from imports.cghs_pmjay_importer import seed_specialties_and_services, import_cghs_and_pmjay_schemes
from imports.provider_tariff_importer import import_provider_tariffs


@pytest.fixture(autouse=True)
def setup_journey_data(db_session):
    seed_specialties_and_services(db_session)
    import_osm_facilities(db_session, force_snapshot=True)
    import_cghs_and_pmjay_schemes(db_session)
    import_provider_tariffs(db_session)


def test_public_facility_directory(client):
    # Unauthenticated / guest access to facility directory
    res = client.get("/api/v1/facilities?verified_only=true")
    assert res.status_code == 200
    facilities = res.json()
    assert len(facilities) >= 1
    assert all(f["verified"] is True for f in facilities)


def test_vertical_journey_service_search(client):
    # Search for knee
    res = client.get("/api/v1/services/search?q=knee")
    assert res.status_code == 200
    services = res.json()
    assert len(services) >= 1
    tkr = next((s for s in services if s["code"] == "ORTHO-TKR"), None)
    assert tkr is not None
    assert "Knee" in tkr["name_en"]
    assert "घुटना" in tkr["name_hi"]


def test_vertical_journey_facility_discovery(client):
    # Discover facilities for ORTHO-TKR
    res = client.get("/api/v1/facilities/search?service_code=ORTHO-TKR")
    assert res.status_code == 200
    facilities = res.json()
    assert len(facilities) >= 3
    # Check Chirayu and Bansal are among options
    names = [f["name"] for f in facilities]
    assert any("Chirayu" in n for n in names)
    assert any("Bansal" in n for n in names)


def test_vertical_journey_estimate_fixture_and_scheme(client):
    # 1. Discover facility ID for Chirayu
    fac_res = client.get("/api/v1/facilities/search?service_code=ORTHO-TKR")
    facilities = fac_res.json()
    chirayu = next(f for f in facilities if "Chirayu" in f["name"])

    # 2. Estimate with Coverage Unknown (retains ₹27,000 unadjusted figure)
    case_id = "CASE-TEST-1001"
    est_res = client.post(
        "/api/v1/estimates/calculate",
        json={
            "case_id": case_id,
            "service_code": "ORTHO-TKR",
            "facility_id": chirayu["id"],
            "room_category": "general",
            "budget_paise": 3000000,  # ₹30,000 budget
        },
    )
    assert est_res.status_code == 200
    est = est_res.json()
    assert est["gross_paise"] == 2700000  # Gross typical ₹27,000
    assert est["scheme_benefit_paise"] == 0  # Coverage unknown -> no unverified deduction
    assert est["net_out_of_pocket_paise"] == 2700000  # Unadjusted ₹27,000 retained
    assert est["breakdown"]["package_base_paise"] == 2400000  # ₹24,000 base package
    assert est["breakdown"]["medicines_paise"] == 200000     # ₹2,000 medicines
    assert est["breakdown"]["followup_paise"] == 100000      # ₹1,000 follow-up
    assert est["estimate_version"] == 1

    # 3. Estimate with PM-JAY Scheme (gives separate ₹22,000 net payable scenario)
    est_pmjay_res = client.post(
        "/api/v1/estimates/calculate",
        json={
            "case_id": case_id,
            "service_code": "ORTHO-TKR",
            "facility_id": chirayu["id"],
            "room_category": "general",
            "scheme_code": "PMJAY",
            "budget_paise": 3000000,
        },
    )
    assert est_pmjay_res.status_code == 200
    est_pmjay = est_pmjay_res.json()
    assert est_pmjay["gross_paise"] == 2700000
    assert est_pmjay["scheme_benefit_paise"] == 500000  # ₹5,000 benefit scenario
    assert est_pmjay["net_out_of_pocket_paise"] == 2200000  # Separate ₹22,000 scenario
    assert est_pmjay["estimate_version"] == 2  # Incremented version


def test_vertical_journey_save_and_reload_plan(client):
    # Calculate initial estimate
    fac_res = client.get("/api/v1/facilities/search?service_code=ORTHO-TKR")
    chirayu = next(f for f in fac_res.json() if "Chirayu" in f["name"])

    case_id = "CASE-PLAN-RELOAD-1"
    est_res = client.post(
        "/api/v1/estimates/calculate",
        json={
            "case_id": case_id,
            "service_code": "ORTHO-TKR",
            "facility_id": chirayu["id"],
            "room_category": "general",
            "budget_paise": 3000000,
        },
    )
    est_id = est_res.json()["id"]

    # Save plan
    save_res = client.post(
        "/api/v1/plans/save",
        json={
            "case_id": case_id,
            "accepted_estimate_id": est_id,
            "budget_paise": 3000000,
        },
    )
    assert save_res.status_code == 200
    plan = save_res.json()
    assert plan["case_id"] == case_id
    assert plan["budget_paise"] == 3000000
    assert plan["estimated_gross_paise"] == 2700000
    assert len(plan["tasks"]) == 4  # 4 confirmed tasks
    task_types = [t["task_type"] for t in plan["tasks"]]
    assert "consultation" in task_types
    assert "test" in task_types
    assert "admission" in task_types
    assert "followup" in task_types

    # Reload plan from DB
    reload_res = client.get(f"/api/v1/plans/{case_id}")
    assert reload_res.status_code == 200
    reloaded = reload_res.json()
    assert reloaded["case_id"] == case_id
    assert reloaded["facility_name"] == chirayu["name"]
    assert reloaded["accepted_estimate"]["id"] == est_id
    assert len(reloaded["tasks"]) == 4
