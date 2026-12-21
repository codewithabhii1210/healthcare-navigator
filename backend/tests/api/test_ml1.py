"""ML1 tests — honest availability, artifact integrity, inference contract.

These tests never need the NSS dataset: they cover the paths that must work
WITHOUT a trained model (honest unavailability) and the serving contract with
a controlled fixture artifact (checksum, release gate, abstention).
The live training path is exercised by `pytest -m live` / scripts/train_ml1.py.
"""
from __future__ import annotations

import hashlib
import json

import pytest

from app.ml.cost import ml1_serving


def _redirect_artifacts(tmp_path, monkeypatch):
    """Point the serving layer at a temporary artifact directory."""
    model = tmp_path / "ml1_model.joblib"
    manifest = tmp_path / "ml1_manifest.json"
    metrics = tmp_path / "ml1_metrics.json"
    card = tmp_path / "ml1_model_card.md"
    monkeypatch.setattr(ml1_serving, "MODEL_PATH", str(model))
    monkeypatch.setattr(ml1_serving, "MANIFEST_PATH", str(manifest))
    monkeypatch.setattr(ml1_serving, "METRICS_PATH", str(metrics))
    monkeypatch.setattr(ml1_serving, "CARD_PATH", str(card))
    monkeypatch.setattr(ml1_serving, "_cache", None)
    return model, manifest


class _FakeModel:
    """Stand-in for an XGBRegressor quantile model (same .predict API)."""

    def __init__(self, value: float) -> None:
        self.value = value

    def predict(self, X):  # noqa: N802 - sklearn API
        import numpy as np

        return np.full(len(X), self.value, dtype=float)


def _write_artifact(tmp_path, monkeypatch, *, released=True, tamper=False,
                    supported_groups=None):
    import joblib

    model_path, manifest_path = _redirect_artifacts(tmp_path, monkeypatch)

    payload = {
        "model_version": "ml1-fixture-0001",
        "models": {
            "lower": _FakeModel(12_000.0),
            "typical": _FakeModel(20_000.0),
            "upper": _FakeModel(30_000.0),
        },
        "encoders": {
            "age": {"45": 0, "60": 1},
            "sex": {"1": 0, "2": 1},
            "sector": {"1": 0, "2": 1},
            "state_code": {"23": 0},
            "facility_category": {"2": 0},
            "ward_category": {"0": 0, "2": 1},
        },
        "feature_names": [
            "age", "sex", "sector", "state_code", "facility_category", "ward_category",
        ],
        "grouped_median": {
            "supported": supported_groups if supported_groups is not None
            else {"23|2": 18_000.0},
            "min_support": 30,
        },
        "global_median": 15_000.0,
        "interval_correction_inr": 1_000.0,
        "interval_level": 0.80,
        "price_year": 2018,
        "config": {
            "served_scope_label": "India (state-level where support allows)",
            "source_link": "https://microdata.gov.in/nada/index.php/catalog/152",
        },
    }
    joblib.dump(payload, model_path)

    digest = hashlib.sha256(model_path.read_bytes()).hexdigest()
    if tamper:  # simulate a swapped/corrupted artifact
        model_path.write_bytes(model_path.read_bytes() + b"X")
        digest = hashlib.sha256(b"something-else").hexdigest()

    manifest = {
        "model_version": "ml1-fixture-0001",
        "released": released,
        "artifact_sha256": digest,
        "interval_level": 0.80,
        "source_link": "https://microdata.gov.in/nada/index.php/catalog/152",
    }
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return payload


# ---------------------------------------------------------------------------
# Path 1: no artifact at all (the state today, before authorized data)
# ---------------------------------------------------------------------------
def test_readiness_is_honest_without_artifact(tmp_path, monkeypatch):
    _redirect_artifacts(tmp_path, monkeypatch)
    status = ml1_serving.readiness()
    assert status["trained"] is False
    assert status["available"] is False
    assert status["released"] is False
    assert status["reason"], "a reason must be given when unavailable"
    assert "NSS" in status["reason"] or "trained" in status["reason"]


def test_estimate_is_honest_unavailable_without_artifact(client, tmp_path, monkeypatch):
    _redirect_artifacts(tmp_path, monkeypatch)
    resp = client.post(
        "/api/v1/ml1/estimate",
        json={
            "age": 45, "sex": 1, "sector": 1, "state_code": 23,
            "facility_category": 2, "ward_category": 0,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "unavailable"
    # No fabricated numbers, ever.
    assert body["typical_inr"] is None
    assert body["lower_inr"] is None
    assert body["upper_inr"] is None
    assert body["reason"]


def test_model_card_is_404_with_reason_when_not_trained(client, tmp_path, monkeypatch):
    _redirect_artifacts(tmp_path, monkeypatch)
    resp = client.get("/api/v1/ml1/model-card")
    assert resp.status_code == 404
    assert "not been trained" in resp.text


def test_readiness_endpoint_without_artifact(client, tmp_path, monkeypatch):
    _redirect_artifacts(tmp_path, monkeypatch)
    resp = client.get("/api/v1/ml1/readiness")
    assert resp.status_code == 200
    body = resp.json()
    assert body["available"] is False
    assert body["trained"] is False
    assert body["source"].startswith("https://microdata.gov.in/")


# ---------------------------------------------------------------------------
# Path 2: serving contract with a controlled fixture artifact
# ---------------------------------------------------------------------------
def test_estimate_serves_interval_and_metadata(client, tmp_path, monkeypatch):
    _write_artifact(tmp_path, monkeypatch)
    resp = client.post(
        "/api/v1/ml1/estimate",
        json={
            "age": 45, "sex": 1, "sector": 1, "state_code": 23,
            "facility_category": 2, "ward_category": 2,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    # typical 20000, bounds 12000-1 +/- correction 1000 -> 11000..31000
    assert body["typical_inr"] == 20_000
    assert body["lower_inr"] == 11_000
    assert body["upper_inr"] == 31_000
    assert body["interval_level"] == 0.80
    assert body["model_version"] == "ml1-fixture-0001"
    assert body["source"].startswith("https://microdata.gov.in/")
    assert body["abstained"] is False
    assert "not a hospital quote" in body["note"]


def test_estimate_abstains_for_unsupported_group(client, tmp_path, monkeypatch):
    # state 23|facility 2 supported; request state 10 -> unsupported group
    _write_artifact(tmp_path, monkeypatch, supported_groups={"23|2": 18_000.0})
    resp = client.post(
        "/api/v1/ml1/estimate",
        json={
            "age": 45, "sex": 1, "sector": 1, "state_code": 10,
            "facility_category": 2, "ward_category": 0,
        },
    )
    body = resp.json()
    assert body["status"] == "ok"
    assert body["abstained"] is True
    assert body["abstain_reason"]
    # honest fallback = global median with a wide band
    assert body["typical_inr"] == 15_000
    assert body["lower_inr"] == 0


def test_tampered_artifact_is_refused(tmp_path, monkeypatch):
    _write_artifact(tmp_path, monkeypatch, tamper=True)
    with pytest.raises(ml1_serving.ModelUnavailable) as exc:
        ml1_serving.predict({"age": 45, "sex": 1, "sector": 1, "state_code": 23,
                             "facility_category": 2, "ward_category": 0})
    assert "integrity" in str(exc.value).lower()


def test_failed_release_gate_is_refused(tmp_path, monkeypatch):
    _write_artifact(tmp_path, monkeypatch, released=False)
    status = ml1_serving.readiness()
    assert status["trained"] is True
    assert status["available"] is False
    assert status["released"] is False
    with pytest.raises(ml1_serving.ModelUnavailable):
        ml1_serving.predict({"age": 45, "sex": 1, "sector": 1, "state_code": 23,
                             "facility_category": 2, "ward_category": 0})


def test_missing_features_are_refused_not_imputed(tmp_path, monkeypatch):
    _write_artifact(tmp_path, monkeypatch)
    with pytest.raises(ml1_serving.ModelUnavailable) as exc:
        ml1_serving.predict({"age": 45})  # sex/sector/state/facility missing
    assert "missing required features" in str(exc.value)


def test_unseen_category_is_flagged_not_silently_mapped(tmp_path, monkeypatch):
    _write_artifact(tmp_path, monkeypatch)
    result = ml1_serving.predict({
        "age": 99,           # not in encoder -> unseen
        "sex": 1, "sector": 1, "state_code": 23,
        "facility_category": 2, "ward_category": 0,
    })
    assert result["status"] == "ok"
    assert any(u.startswith("age=") for u in result["unseen_categories"])


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def test_estimate_rejects_out_of_range_inputs(client):
    resp = client.post(
        "/api/v1/ml1/estimate",
        json={"age": 200, "sex": 1, "sector": 1, "state_code": 23,
              "facility_category": 2},
    )
    assert resp.status_code == 422


def test_estimate_rejects_bad_sex_code(client):
    resp = client.post(
        "/api/v1/ml1/estimate",
        json={"age": 45, "sex": 5, "sector": 1, "state_code": 23,
              "facility_category": 2},
    )
    assert resp.status_code == 422


def test_feature_catalog_carries_real_ddi_labels(client):
    resp = client.get("/api/v1/ml1/feature-catalog")
    assert resp.status_code == 200
    body = resp.json()
    assert "DDI" in body["source"]
    states = body["state_code"]
    assert len(states) == 36
    mp = next(s for s in states if s["code"] == 23)
    assert mp["en"] == "Madhya Pradesh"
    assert mp["hi"] == "मध्य प्रदेश"
    # facility codes documented by the DDI: govt / charity / private
    assert [f["code"] for f in body["facility_category"]] == [1, 2, 3]
    assert body["sex"][2]["en"] == "Transgender"
