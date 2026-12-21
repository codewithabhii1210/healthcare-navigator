"""ML1 — Medical Cost Prediction API (checkpoints 09 + 13).

Endpoints
---------
POST /api/v1/ml1/estimate    typed inference with interval + scope
GET  /api/v1/ml1/readiness   honest artifact / release-gate status
GET  /api/v1/ml1/model-card  the model card written at training time

Honesty rules (non-negotiable):
* No estimate is ever returned without interval, model version and source.
* When the model is not trained, did not pass the release gate, or fails
  integrity checks, the response is ``status: "unavailable"`` with a reason —
  never a fabricated number.
* The response clearly states it is a population-level indicative band, not
  a hospital quote, and never includes scheme reimbursement as a cash price.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app.ml.cost import ml1_serving

router = APIRouter(tags=["ml1"])


class ML1EstimateRequest(BaseModel):
    """Features available BEFORE estimation (leakage-safe, ml1_config)."""

    age: int = Field(..., ge=0, le=120, description="age in years at intake")
    sex: int = Field(..., ge=1, le=3, description="1=male, 2=female, 3=transgender (DDI Gender codes)")
    sector: int = Field(..., ge=1, le=2, description="1=rural, 2=urban (DDI Sector codes)")
    state_code: int = Field(..., ge=1, le=36, description="state/UT code (DDI State_code, 01-36)")
    facility_category: int = Field(
        ..., ge=1, le=3,
        description="1=govt/public, 2=charitable/NGO, 3=private (DDI Type_of_medical_institution)",
    )
    ward_category: int = Field(
        default=0, ge=0, le=3,
        description="0=unknown/pre-admission, 1=free, 2=paying general, 3=paying special",
    )
    place_of_hospitalisation: Optional[int] = Field(
        default=None, ge=1, le=5,
        description="1-5 per DDI Place_of_hospitalisation_code (known at intake only)",
    )
    service_group: Optional[str] = Field(
        default=None, max_length=32, description="confirmed service group label"
    )
    lang: str = Field(default="hi", pattern="^(hi|en)$")


class ML1EstimateResponse(BaseModel):
    status: str  # 'ok' | 'unavailable'
    lower_inr: Optional[int] = None
    typical_inr: Optional[int] = None
    upper_inr: Optional[int] = None
    interval_level: Optional[float] = None
    model_version: Optional[str] = None
    price_year: Optional[int] = None
    scope: Optional[str] = None
    source: Optional[str] = None
    abstained: Optional[bool] = None
    abstain_reason: Optional[str] = None
    unseen_categories: Optional[list] = None
    note: Optional[str] = None
    reason: Optional[str] = None
    reason_hi: Optional[str] = None


class ML1ReadinessResponse(BaseModel):
    trained: bool
    released: bool
    available: bool
    interval_level: Optional[float] = None
    model_version: Optional[str] = None
    price_year: Optional[int] = None
    source: str
    rows_tested: Optional[int] = None
    test_mae_inr: Optional[float] = None
    test_coverage: Optional[float] = None
    reason: Optional[str] = None
    reason_hi: Optional[str] = None


def _features(req: ML1EstimateRequest) -> Dict[str, Any]:
    feats: Dict[str, Any] = {
        "age": req.age,
        "sex": req.sex,
        "sector": req.sector,
        "state_code": req.state_code,
        "facility_category": req.facility_category,
        "ward_category": req.ward_category,
    }
    if req.place_of_hospitalisation is not None:
        feats["place_of_hospitalisation"] = req.place_of_hospitalisation
    if req.service_group:
        feats["service_group"] = req.service_group
    return feats


@router.post("/ml1/estimate", response_model=ML1EstimateResponse)
def ml1_estimate(req: ML1EstimateRequest) -> ML1EstimateResponse:
    """Population-level indicative cost band for one inpatient episode."""
    try:
        result = ml1_serving.predict(_features(req))
    except ml1_serving.ModelUnavailable as exc:
        return ML1EstimateResponse(
            status="unavailable",
            reason=exc.reason,
            reason_hi=exc.reason_hi,
            source=ml1_serving.readiness().get("source"),
        )
    return ML1EstimateResponse(**result)


@router.get("/ml1/readiness", response_model=ML1ReadinessResponse)
def ml1_readiness() -> ML1ReadinessResponse:
    """Whether a trained, gate-passed model artifact exists right now."""
    return ML1ReadinessResponse(**ml1_serving.readiness())


@router.get("/ml1/feature-catalog")
def ml1_feature_catalog() -> Dict[str, Any]:
    """Real value labels for every ML1 input, copied from the official NSS
    DDI codebook (never invented) — used to render the patient-facing form."""
    from app.ml.cost import ml1_config

    return ml1_config.FEATURE_CATALOG


@router.get("/ml1/model-card", response_model=None)
def ml1_model_card() -> PlainTextResponse:
    """The model card written at training time (plain markdown)."""
    text = ml1_serving.model_card_text()
    if text is None:
        # Honest 404 with a reason, not an empty card.
        return PlainTextResponse(
            "No model card: ML1 has not been trained yet. The card is written "
            "by scripts/train_ml1.py after the release gate passes.\n",
            status_code=404,
        )
    return PlainTextResponse(text, media_type="text/markdown; charset=utf-8")
