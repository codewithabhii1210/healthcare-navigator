from app.models.facility import Facility, Service
from app.models.pricing import PriceRecord, Scheme
from imports.osm_importer import import_osm_facilities
from imports.cghs_pmjay_importer import seed_specialties_and_services, import_cghs_and_pmjay_schemes
from imports.provider_tariff_importer import import_provider_tariffs


def test_full_public_data_import_pipeline(db_session):
    # 1. Specialties and Services
    services = seed_specialties_and_services(db_session)
    assert len(services) >= 5
    assert "ORTHO-TKR" in services
    assert "EYE-CATARACT-PHACO" in services
    assert "DIAG-MRI-KNEE" in services

    # 2. OSM Facilities (using snapshot fallback)
    osm_res = import_osm_facilities(db_session, force_snapshot=True)
    assert osm_res["status"] == "success"
    assert osm_res["added"] >= 10

    # Verify real Bhopal facilities
    facilities = db_session.query(Facility).all()
    facility_names = [f.name for f in facilities]
    assert any("AIIMS" in n for n in facility_names)
    assert any("Bansal" in n for n in facility_names)
    assert any("Hamidia" in n for n in facility_names)

    # Verify emergency capable flags
    emergency_facilities = [f for f in facilities if f.emergency_capable]
    assert len(emergency_facilities) >= 4

    # 3. Scheme policies
    scheme_res = import_cghs_and_pmjay_schemes(db_session)
    assert scheme_res["status"] == "success"
    pmjay = db_session.query(Scheme).filter(Scheme.code == "PMJAY").first()
    assert pmjay is not None
    assert pmjay.rules["max_annual_family_cap_paise"] == 50000000  # ₹5 Lakh

    # 4. Provider Tariffs
    tariff_res = import_provider_tariffs(db_session)
    assert tariff_res["status"] == "success"
    assert tariff_res["prices_synced"] >= 8

    # Verify the ₹30,000 fixture package exists
    fixture_price = (
        db_session.query(PriceRecord)
        .join(Facility)
        .join(Service)
        .filter(Service.code == "ORTHO-TKR", PriceRecord.room_category == "general")
        .first()
    )
    assert fixture_price is not None
    assert fixture_price.typical_paise == 2700000  # ₹27,000 gross typical
    assert fixture_price.lower_paise == 2400000    # ₹24,000 base package


def test_idempotent_import_creates_zero_duplicates(db_session):
    # Run once
    seed_specialties_and_services(db_session)
    import_osm_facilities(db_session, force_snapshot=True)
    import_cghs_and_pmjay_schemes(db_session)
    import_provider_tariffs(db_session)

    fac_count_1 = db_session.query(Facility).count()
    svc_count_1 = db_session.query(Service).count()
    price_count_1 = db_session.query(PriceRecord).count()
    scheme_count_1 = db_session.query(Scheme).count()

    # Run second time
    seed_specialties_and_services(db_session)
    import_osm_facilities(db_session, force_snapshot=True)
    import_cghs_and_pmjay_schemes(db_session)
    import_provider_tariffs(db_session)

    fac_count_2 = db_session.query(Facility).count()
    svc_count_2 = db_session.query(Service).count()
    price_count_2 = db_session.query(PriceRecord).count()
    scheme_count_2 = db_session.query(Scheme).count()

    assert fac_count_1 == fac_count_2, "Facility count must not increase on duplicate import"
    assert svc_count_1 == svc_count_2, "Service count must not increase on duplicate import"
    assert price_count_1 == price_count_2, "Price count must not increase on duplicate import"
    assert scheme_count_1 == scheme_count_2, "Scheme count must not increase on duplicate import"


def test_admin_source_refresh_endpoint(client, admin_auth_header, db_session):
    # Initialize sources
    import_cghs_and_pmjay_schemes(db_session)
    import_osm_facilities(db_session, force_snapshot=True)

    # Refresh via admin API
    res = client.post("/api/v1/admin/sources/osm_facilities/refresh", headers=admin_auth_header)
    assert res.status_code == 200
    assert "completed" in res.json()["message"]

    # List sources
    sources_res = client.get("/api/v1/admin/sources", headers=admin_auth_header)
    assert sources_res.status_code == 200
    sources = sources_res.json()
    assert len(sources) >= 1
    osm_source = next((s for s in sources if s["source_key"] == "osm_facilities"), None)
    assert osm_source is not None
    assert osm_source["license"].startswith("ODbL")
