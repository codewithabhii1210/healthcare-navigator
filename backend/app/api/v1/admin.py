from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import require_admin
from app.models.user import User
from app.models.facility import Facility, Service
from app.models.pricing import PriceRecord, Scheme
from app.models.source import SourceRegister
from app.models.audit import AuditLog
from app.services.reliability_service import (
    scan_data_reliability_anomalies,
    apply_reliability_action,
)
from app.schemas.catalog import (
    FacilityCreate,
    FacilityUpdate,
    FacilityResponse,
    ServiceCreate,
    ServiceUpdate,
    ServiceResponse,
    PriceRecordCreate,
    PriceRecordUpdate,
    PriceRecordResponse,
    SchemeCreate,
    SchemeUpdate,
    SchemeResponse,
    SourceResponse,
)

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def utcnow():
    return datetime.now(timezone.utc)


# ---- FACILITIES ----
@router.get("/facilities", response_model=List[FacilityResponse])
def list_facilities(
    skip: int = 0,
    limit: int = 100,
    city: Optional[str] = None,
    verified_only: bool = False,
    db: Session = Depends(get_db),
):
    q = db.query(Facility)
    if city:
        q = q.filter(Facility.city.ilike(f"%{city}%"))
    if verified_only:
        q = q.filter(Facility.verified.is_(True))
    return q.offset(skip).limit(limit).all()


@router.post("/facilities", response_model=FacilityResponse, status_code=status.HTTP_201_CREATED)
def create_facility(
    req: FacilityCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    facility = Facility(**req.model_dump())
    db.add(facility)
    db.flush()

    audit = AuditLog(
        user_id=admin.id,
        action="create",
        entity_type="facility",
        entity_id=str(facility.id),
        changes=req.model_dump(),
    )
    db.add(audit)
    db.commit()
    db.refresh(facility)
    return facility


@router.put("/facilities/{facility_id}", response_model=FacilityResponse)
def update_facility(
    facility_id: int,
    req: FacilityUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    facility = db.query(Facility).filter(Facility.id == facility_id).first()
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")

    updates = req.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(facility, k, v)
    facility.updated_at = utcnow()

    audit = AuditLog(
        user_id=admin.id,
        action="update",
        entity_type="facility",
        entity_id=str(facility.id),
        changes=updates,
    )
    db.add(audit)
    db.commit()
    db.refresh(facility)
    return facility


@router.delete("/facilities/{facility_id}")
def delete_facility(
    facility_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    facility = db.query(Facility).filter(Facility.id == facility_id).first()
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")

    audit = AuditLog(
        user_id=admin.id,
        action="delete",
        entity_type="facility",
        entity_id=str(facility_id),
        changes={"name": facility.name},
    )
    db.add(audit)
    db.delete(facility)
    db.commit()
    return {"message": "Facility removed"}


# ---- SERVICES ----
@router.get("/services", response_model=List[ServiceResponse])
def list_services(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(Service).offset(skip).limit(limit).all()


@router.post("/services", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
def create_service(
    req: ServiceCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = db.query(Service).filter(Service.code == req.code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Service with this code already exists")

    service = Service(**req.model_dump())
    db.add(service)
    db.flush()

    audit = AuditLog(
        user_id=admin.id,
        action="create",
        entity_type="service",
        entity_id=str(service.id),
        changes=req.model_dump(),
    )
    db.add(audit)
    db.commit()
    db.refresh(service)
    return service


@router.put("/services/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: int,
    req: ServiceUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    updates = req.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(service, k, v)

    audit = AuditLog(
        user_id=admin.id,
        action="update",
        entity_type="service",
        entity_id=str(service.id),
        changes=updates,
    )
    db.add(audit)
    db.commit()
    db.refresh(service)
    return service


# ---- PRICE RECORDS ----
@router.get("/prices", response_model=List[PriceRecordResponse])
def list_prices(
    facility_id: Optional[int] = None,
    service_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    q = db.query(PriceRecord)
    if facility_id:
        q = q.filter(PriceRecord.facility_id == facility_id)
    if service_id:
        q = q.filter(PriceRecord.service_id == service_id)
    return q.offset(skip).limit(limit).all()


@router.post("/prices", response_model=PriceRecordResponse, status_code=status.HTTP_201_CREATED)
def create_price_record(
    req: PriceRecordCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    price = PriceRecord(**req.model_dump())
    db.add(price)
    db.flush()

    audit = AuditLog(
        user_id=admin.id,
        action="create",
        entity_type="price",
        entity_id=str(price.id),
        changes=req.model_dump(),
    )
    db.add(audit)
    db.commit()
    db.refresh(price)
    return price


@router.put("/prices/{price_id}", response_model=PriceRecordResponse)
def update_price_record(
    price_id: int,
    req: PriceRecordUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    price = db.query(PriceRecord).filter(PriceRecord.id == price_id).first()
    if not price:
        raise HTTPException(status_code=404, detail="Price record not found")

    updates = req.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(price, k, v)
    price.updated_at = utcnow()

    audit = AuditLog(
        user_id=admin.id,
        action="update",
        entity_type="price",
        entity_id=str(price.id),
        changes=updates,
    )
    db.add(audit)
    db.commit()
    db.refresh(price)
    return price


# ---- SCHEMES ----
@router.get("/schemes", response_model=List[SchemeResponse])
def list_schemes(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(Scheme).offset(skip).limit(limit).all()


@router.post("/schemes", response_model=SchemeResponse, status_code=status.HTTP_201_CREATED)
def create_scheme(
    req: SchemeCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = db.query(Scheme).filter(Scheme.code == req.code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Scheme with this code already exists")

    scheme = Scheme(**req.model_dump())
    db.add(scheme)
    db.flush()

    audit = AuditLog(
        user_id=admin.id,
        action="create",
        entity_type="scheme",
        entity_id=str(scheme.id),
        changes=req.model_dump(),
    )
    db.add(audit)
    db.commit()
    db.refresh(scheme)
    return scheme


@router.put("/schemes/{scheme_id}", response_model=SchemeResponse)
def update_scheme(
    scheme_id: int,
    req: SchemeUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")

    updates = req.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(scheme, k, v)

    audit = AuditLog(
        user_id=admin.id,
        action="update",
        entity_type="scheme",
        entity_id=str(scheme.id),
        changes=updates,
    )
    db.add(audit)
    db.commit()
    db.refresh(scheme)
    return scheme


class ReliabilityReviewRequest(BaseModel):
    entity_type: str  # 'facility' | 'price'
    entity_id: int
    action: str  # 'approve' | 'reject' | 'deactivate'


# ---- RELIABILITY QUEUE ----
@router.get("/reliability/queue")
def get_reliability_queue(db: Session = Depends(get_db)):
    """Runs automated checks for contradictory claims, implausible prices, and missing provenance."""
    return scan_data_reliability_anomalies(db)


@router.post("/reliability/review")
def review_reliability_anomaly(
    req: ReliabilityReviewRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        res = apply_reliability_action(
            db=db,
            admin_id=admin.id,
            entity_type=req.entity_type,
            entity_id=req.entity_id,
            action=req.action,
        )
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ---- ML EVALUATION ----
@router.get("/ml/evaluation")
def get_ml_evaluation():
    import os
    import json
    metrics_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "ml", "artifacts", "cost_model_metrics.json")
    )
    if os.path.exists(metrics_path):
        with open(metrics_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "status": "not_trained_yet",
        "message": "Run scripts/train_all.py to train cost regression model and generate held-out evaluation metrics.",
        "sample_count": 0,
        "model_mae_inr": None,
        "baseline_mae_inr": None,
    }


# ---- SOURCES ----
@router.get("/sources", response_model=List[SourceResponse])
def list_sources(db: Session = Depends(get_db)):
    return db.query(SourceRegister).order_by(SourceRegister.id.asc()).all()


@router.post("/sources/{source_key}/refresh")
def refresh_source(
    source_key: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    source = db.query(SourceRegister).filter(SourceRegister.source_key == source_key).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    from imports.osm_importer import import_osm_facilities
    from imports.provider_tariff_importer import import_provider_tariffs
    from imports.cghs_pmjay_importer import import_cghs_and_pmjay_schemes

    result = {}
    if source_key == "osm_facilities":
        result = import_osm_facilities(db, force_snapshot=False)
    elif source_key in ("nha_pmjay", "cghs_bhopal"):
        result = import_cghs_and_pmjay_schemes(db)
    elif source_key == "public_tariffs":
        result = import_provider_tariffs(db)
    else:
        raise HTTPException(status_code=400, detail="Unknown source key for refresh")

    audit = AuditLog(
        user_id=admin.id,
        action="refresh",
        entity_type="source",
        entity_id=source_key,
        changes=result,
    )
    db.add(audit)
    db.commit()

    return {"message": f"Source {source_key} refresh completed", "result": result}


# ---- AUDIT LOGS ----
@router.get("/audit-logs")
def list_audit_logs(
    skip: int = 0,
    limit: int = 100,
    entity_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if entity_type:
        q = q.filter(AuditLog.entity_type == entity_type)
    logs = q.order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()
    return [
        {
            "id": log_entry.id,
            "user_id": log_entry.user_id,
            "action": log_entry.action,
            "entity_type": log_entry.entity_type,
            "entity_id": log_entry.entity_id,
            "changes": log_entry.changes,
            "timestamp": log_entry.timestamp.isoformat(),
        }
        for log_entry in logs
    ]
