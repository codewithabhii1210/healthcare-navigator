from typing import Dict, Any, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.estimate import Plan, Estimate
from app.models.document import BillAudit, BillItem
from app.models.pricing import PriceRecord


def audit_medical_bill_items(
    db: Session,
    plan_id: int,
    user_id: int,
    raw_bill_number: Optional[str],
    bill_date: Optional[str],
    items_data: List[Dict[str, Any]],
) -> BillAudit:
    """
    M9 Medical Bill Audit:
    Audits bill items against the accepted estimate, package inclusions, and arithmetic checks.
    Never uses inflammatory fraud labels; provides respectful questions for the hospital billing desk.
    """
    plan = db.query(Plan).filter(Plan.id == plan_id).first()
    if not plan:
        raise ValueError(f"Plan ID {plan_id} not found")

    accepted_est = (
        db.query(Estimate).filter(Estimate.id == plan.accepted_estimate_id).first()
        if plan.accepted_estimate_id
        else None
    )

    package_inclusions = []
    if accepted_est:
        price = (
            db.query(PriceRecord)
            .filter(
                PriceRecord.facility_id == accepted_est.facility_id,
                PriceRecord.service_id == accepted_est.service_id,
                PriceRecord.room_category == accepted_est.room_category,
            )
            .first()
        )
        if price:
            package_inclusions = [inc.lower().replace("_", " ") for inc in price.inclusions]

    audit_flags = []
    bill_items = []
    total_claimed = 0

    seen_item_keys = set()

    for item in items_data:
        name = item.get("item_name", "").strip()
        qty = float(item.get("quantity", 1.0))
        rate_paise = int(item.get("rate_paise", 0))
        line_total = int(item.get("total_paise", rate_paise * qty))
        item_date = item.get("item_date") or bill_date or datetime.now().strftime("%Y-%m-%d")

        total_claimed += line_total

        flag_type = None
        flag_explanation = None
        question_for_desk = None

        # Check 1: Arithmetic consistency
        expected_total = int(rate_paise * qty)
        if abs(line_total - expected_total) > 100:  # > ₹1 discrepancy
            flag_type = "arithmetic_inconsistency"
            diff_rs = abs(line_total - expected_total) / 100
            flag_explanation = f"Line total (₹{line_total/100}) does not match quantity × rate (₹{expected_total/100}). Discrepancy: ₹{diff_rs}."
            question_for_desk = f"Could you please review the multiplication calculation for '{name}'?"
            audit_flags.append(flag_explanation)

        # Check 2: Duplicate item on the SAME date
        item_key = (name.lower(), item_date, rate_paise)
        if item_key in seen_item_keys and not flag_type:
            flag_type = "possible_duplicate"
            flag_explanation = f"Possible duplicate billing: '{name}' appears multiple times with the same rate on {item_date}."
            question_for_desk = f"Was '{name}' administered twice on {item_date}, or is this a duplicated billing line?"
            audit_flags.append(flag_explanation)
        seen_item_keys.add(item_key)

        # Check 3: Package inclusion duplicate charging
        if package_inclusions and not flag_type:
            for inc in package_inclusions:
                if (inc in name.lower() or name.lower() in inc) and len(inc) >= 3:
                    flag_type = "included_in_package"
                    flag_explanation = f"'{name}' appears to be already covered under the accepted all-inclusive package ({inc})."
                    question_for_desk = f"Since our accepted estimate includes '{inc}', should '{name}' be charged as an extra line?"
                    audit_flags.append(flag_explanation)
                    break

        bill_item = BillItem(
            item_name=name,
            item_date=item_date,
            quantity=qty,
            rate_paise=rate_paise,
            total_paise=line_total,
            flag_type=flag_type,
            flag_explanation=flag_explanation,
            question_for_desk=question_for_desk,
            is_approved=flag_type is None,  # unflagged items approved by default
            is_dismissed=False,
        )
        bill_items.append(bill_item)

    bill_audit = BillAudit(
        plan_id=plan.id,
        user_id=user_id,
        raw_bill_number=raw_bill_number,
        bill_date=bill_date,
        total_claimed_paise=total_claimed,
        total_approved_paise=sum(b.total_paise for b in bill_items if b.is_approved),
        status="review" if audit_flags else "reconciled",
        flags=audit_flags,
    )
    db.add(bill_audit)
    db.flush()

    for bi in bill_items:
        bi.bill_audit_id = bill_audit.id
        db.add(bi)

    db.commit()
    db.refresh(bill_audit)
    return bill_audit


def reconcile_approved_expenses_into_plan(db: Session, bill_audit_id: int) -> Plan:
    """
    Idempotently imports approved bill expenses into the active Plan.
    Running twice or on retry will count approved expenses exactly once.
    """
    bill_audit = db.query(BillAudit).filter(BillAudit.id == bill_audit_id).first()
    if not bill_audit:
        raise ValueError("Bill audit record not found")

    plan = db.query(Plan).filter(Plan.id == bill_audit.plan_id).first()
    if not plan:
        raise ValueError("Plan not found")

    # Sum all approved bill items across all bill audits for this plan (idempotent calculation)
    all_audits = db.query(BillAudit).filter(BillAudit.plan_id == plan.id).all()
    total_approved = 0
    for aud in all_audits:
        approved_in_audit = sum(i.total_paise for i in aud.items if i.is_approved)
        total_approved += approved_in_audit
        aud.total_approved_paise = approved_in_audit
        aud.status = "reconciled"

    plan.actual_expenses_paise = total_approved
    db.commit()
    db.refresh(plan)
    return plan
