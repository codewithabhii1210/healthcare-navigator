import numpy as np
import pytest
from app.models.facility import Facility
from imports.osm_importer import import_osm_facilities
from imports.cghs_pmjay_importer import seed_specialties_and_services, import_cghs_and_pmjay_schemes
from imports.provider_tariff_importer import import_provider_tariffs
from app.ml.cost.regressor import (
    PureNumpyLinearRegressor,
    extract_features,
    evaluate_model_vs_median_baseline,
)
from app.services.ranking_optimizer import (
    screen_scheme_coverage,
    rank_facilities_multi_criteria,
    optimize_budget_options,
)


@pytest.fixture(autouse=True)
def setup_data(db_session):
    seed_specialties_and_services(db_session)
    import_osm_facilities(db_session, force_snapshot=True)
    import_cghs_and_pmjay_schemes(db_session)
    import_provider_tariffs(db_session)


def test_cost_regression_and_group_kfold_evaluation(db_session):
    # Prepare dummy records
    records = [
        {"service_category": "package", "facility_type": "hospital", "room_category": "general", "emergency_capable": True, "typical_paise": 2700000, "sample_count": 10, "facility_id": 1},
        {"service_category": "package", "facility_type": "hospital", "room_category": "semi_private", "emergency_capable": True, "typical_paise": 3600000, "sample_count": 10, "facility_id": 1},
        {"service_category": "package", "facility_type": "hospital", "room_category": "semi_private", "emergency_capable": True, "typical_paise": 18500000, "sample_count": 20, "facility_id": 2},
        {"service_category": "package", "facility_type": "hospital", "room_category": "general", "emergency_capable": True, "typical_paise": 7800000, "sample_count": 30, "facility_id": 3},
        {"service_category": "test", "facility_type": "clinic", "room_category": "any", "emergency_capable": False, "typical_paise": 500000, "sample_count": 40, "facility_id": 4},
        {"service_category": "test", "facility_type": "clinic", "room_category": "any", "emergency_capable": False, "typical_paise": 32000, "sample_count": 100, "facility_id": 5},
    ]

    X, y, groups = extract_features(records)
    assert X.shape[0] == 6
    assert X.shape[1] == 5
    assert len(y) == 6

    # Test pure numpy regressor
    reg = PureNumpyLinearRegressor(alpha=1.0)
    reg.fit(X, y)
    preds = reg.predict(X)
    assert len(preds) == 6
    assert np.all(preds >= 0)

    # Test GroupKFold evaluation
    metrics = evaluate_model_vs_median_baseline(X, y, groups, n_splits=3)
    assert "model_mae_inr" in metrics
    assert "baseline_mae_inr" in metrics
    assert metrics["sample_count"] == 6
    assert "recommendation" in metrics


def test_scheme_screening_service(db_session):
    # Facility 1: Chirayu (empanelled in PM-JAY)
    chirayu = db_session.query(Facility).filter(Facility.name.ilike("%Chirayu%")).first()
    assert chirayu is not None
    chirayu_id = chirayu.id

    # 1. With PM-JAY
    pmjay_res = screen_scheme_coverage(
        db=db_session,
        scheme_code="PMJAY",
        facility_id=chirayu_id,
        service_code="ORTHO-TKR",
        room_category="general",
    )
    assert pmjay_res["status"] == "potentially_eligible"
    assert pmjay_res["eligible_benefit_paise"] > 0
    assert "https://beneficiary.nha.gov.in/" in pmjay_res["verification_url"]

    # 2. Coverage Unknown
    none_res = screen_scheme_coverage(
        db=db_session,
        scheme_code="NONE",
        facility_id=chirayu_id,
        service_code="ORTHO-TKR",
    )
    assert none_res["status"] == "coverage_unknown"
    assert none_res["eligible_benefit_paise"] == 0


def test_ranking_and_score_contributions():
    sample_facilities = [
        {"id": 1, "name": "Facility A", "typical_paise": 2700000, "distance_km": 4.5, "emergency_capable": True},
        {"id": 2, "name": "Facility B", "typical_paise": 3600000, "distance_km": 2.1, "emergency_capable": False},
        {"id": 3, "name": "Facility C", "typical_paise": 18000000, "distance_km": 8.0, "emergency_capable": True},
    ]

    # Prioritize Cost
    ranked_cost = rank_facilities_multi_criteria(
        sample_facilities, weight_cost=0.8, weight_distance=0.1, weight_availability=0.1
    )
    assert ranked_cost[0]["id"] == 1  # Lowest cost is top
    assert "Lowest typical cost" in ranked_cost[0]["ranking_explanation"]

    # Prioritize Distance
    ranked_dist = rank_facilities_multi_criteria(
        sample_facilities, weight_cost=0.1, weight_distance=0.8, weight_availability=0.1
    )
    assert ranked_dist[0]["id"] == 2  # Closest distance is top
    assert "Closest to your location" in ranked_dist[0]["ranking_explanation"]


def test_budget_optimizer(db_session):
    # ₹30,000 budget test case for ORTHO-TKR
    budget_res = optimize_budget_options(
        db=db_session,
        service_code="ORTHO-TKR",
        target_budget_paise=3000000,  # ₹30,000
    )
    assert budget_res["target_budget_paise"] == 3000000
    assert budget_res["total_options_evaluated"] >= 3
    assert "cheapest_option" in budget_res
    assert budget_res["cheapest_option"]["typical_paise"] == 2700000  # ₹27,000 fixture option fits!
    assert budget_res["cheapest_option"]["budget_status"] == "may_exceed_budget" or budget_res["cheapest_option"]["budget_status"] == "within_budget"
