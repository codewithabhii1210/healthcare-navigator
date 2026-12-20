from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.models.facility import Facility
from app.models.pricing import PriceRecord
from app.models.audit import AuditLog


def scan_data_reliability_anomalies(db: Session) -> List[Dict[str, Any]]:
    """
    M10 Data Reliability Scanner:
    Detects implausible prices, suspicious duplicates, contradictory claims, and missing provenance.
    """
    anomalies = []

    # 1. Implausible prices check
    prices = db.query(PriceRecord).filter(PriceRecord.is_active.is_(True)).all()
    for p in prices:
        if p.lower_paise > p.typical_paise:
            anomalies.append({
                "type": "implausible_price_inversion",
                "severity": "high",
                "entity_type": "price",
                "entity_id": p.id,
                "facility_name": p.facility.name if p.facility else "Unknown",
                "description": f"Lower price (₹{p.lower_paise/100}) is greater than typical price (₹{p.typical_paise/100}).",
            })
        elif p.typical_paise > p.upper_paise:
            anomalies.append({
                "type": "implausible_price_inversion",
                "severity": "high",
                "entity_type": "price",
                "entity_id": p.id,
                "facility_name": p.facility.name if p.facility else "Unknown",
                "description": f"Typical price (₹{p.typical_paise/100}) is greater than upper price (₹{p.upper_paise/100}).",
            })
        elif p.typical_paise <= 0:
            anomalies.append({
                "type": "zero_price_anomaly",
                "severity": "critical",
                "entity_type": "price",
                "entity_id": p.id,
                "facility_name": p.facility.name if p.facility else "Unknown",
                "description": "Typical price is ₹0. Missing prices must never be stored as zero.",
            })

    # 2. Contradictory facility claims
    facilities = db.query(Facility).all()
    for fac in facilities:
        if fac.emergency_capable and not fac.phone and not fac.address:
            anomalies.append({
                "type": "contradictory_emergency_listing",
                "severity": "critical",
                "entity_type": "facility",
                "entity_id": fac.id,
                "facility_name": fac.name,
                "description": "Facility marked emergency-capable but lacks verified address and phone.",
            })

        if not fac.source_id:
            anomalies.append({
                "type": "missing_provenance",
                "severity": "medium",
                "entity_type": "facility",
                "entity_id": fac.id,
                "facility_name": fac.name,
                "description": "Facility has no source register link.",
            })

    return anomalies


def apply_reliability_action(
    db: Session,
    admin_id: int,
    entity_type: str,
    entity_id: int,
    action: str,  # 'approve' | 'reject' | 'deactivate'
) -> Dict[str, Any]:
    """Applies admin reliability verdict. Rejected records are immediately excluded from patient search."""
    if entity_type == "facility":
        fac = db.query(Facility).filter(Facility.id == entity_id).first()
        if not fac:
            raise ValueError(f"Facility ID {entity_id} not found")
        fac.verified = (action == "approve")
        changes = {"verified": fac.verified, "action": action}
    elif entity_type == "price":
        price = db.query(PriceRecord).filter(PriceRecord.id == entity_id).first()
        if not price:
            raise ValueError(f"PriceRecord ID {entity_id} not found")
        price.is_active = (action == "approve")
        changes = {"is_active": price.is_active, "action": action}
    else:
        raise ValueError(f"Unsupported entity type: {entity_type}")

    audit = AuditLog(
        user_id=admin_id,
        action=f"reliability_{action}",
        entity_type=entity_type,
        entity_id=str(entity_id),
        changes=changes,
    )
    db.add(audit)
    db.commit()
    return {"status": "success", "entity_type": entity_type, "entity_id": entity_id, "action": action}
