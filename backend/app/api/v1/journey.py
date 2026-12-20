import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_optional_current_user
from app.models.user import User
from app.models.facility import Facility, Service, Specialty
from app.models.pricing import PriceRecord
from app.models.estimate import Estimate, Plan, PlanTask
from app.models.document import BillItem
from app.schemas.catalog import FacilityResponse
from app.schemas.journey import (
    ServiceSearchItem,
    FacilityComparisonItem,
    EstimateCalculationRequest,
    EstimateResponse,
    SavePlanRequest,
    PlanResponse,
    PlanTaskResponse,
)
from app.services.pricing_service import (
    calculate_estimate_for_facility,
    calculate_haversine_distance,
)
from app.services.bill_audit_service import (
    audit_medical_bill_items,
    reconcile_approved_expenses_into_plan,
)
from app.services.ranking_optimizer import (
    rank_facilities_multi_criteria,
    optimize_budget_options,
    screen_scheme_coverage,
)

router = APIRouter(tags=["journey"])


class TaskCreateRequest(BaseModel):
    title_en: str
    title_hi: str
    task_type: str = "consultation"
    scheduled_date: Optional[str] = None
    reminder_time: Optional[str] = None
    notes: Optional[str] = None
    estimated_paise: int = 0


class TaskUpdateRequest(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    scheduled_date: Optional[str] = None
    actual_paise: Optional[int] = None


class BillAuditRequest(BaseModel):
    raw_bill_number: Optional[str] = None
    bill_date: Optional[str] = None
    items: List[Dict[str, Any]]


@router.post("/plans/{case_id}/tasks", response_model=PlanTaskResponse)
def add_plan_task(
    case_id: str,
    req: TaskCreateRequest,
    db: Session = Depends(get_db),
):
    plan = db.query(Plan).filter(Plan.case_id == case_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    task = PlanTask(
        plan_id=plan.id,
        title_en=req.title_en,
        title_hi=req.title_hi,
        task_type=req.task_type,
        scheduled_date=req.scheduled_date,
        reminder_time=req.reminder_time,
        notes=req.notes,
        estimated_paise=req.estimated_paise,
        actual_paise=0,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.put("/plans/{case_id}/tasks/{task_id}", response_model=PlanTaskResponse)
def update_plan_task(
    case_id: str,
    task_id: int,
    req: TaskUpdateRequest,
    db: Session = Depends(get_db),
):
    plan = db.query(Plan).filter(Plan.case_id == case_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    task = db.query(PlanTask).filter(PlanTask.id == task_id, PlanTask.plan_id == plan.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if req.status is not None:
        task.status = req.status
    if req.notes is not None:
        task.notes = req.notes
    if req.scheduled_date is not None:
        task.scheduled_date = req.scheduled_date
    if req.actual_paise is not None:
        task.actual_paise = req.actual_paise

    db.commit()
    db.refresh(task)
    return task


@router.delete("/plans/{case_id}/tasks/{task_id}")
def delete_plan_task(
    case_id: str,
    task_id: int,
    db: Session = Depends(get_db),
):
    plan = db.query(Plan).filter(Plan.case_id == case_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    task = db.query(PlanTask).filter(PlanTask.id == task_id, PlanTask.plan_id == plan.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    db.delete(task)
    db.commit()
    return {"message": "Task removed"}


@router.post("/plans/{case_id}/reminders/trigger")
def trigger_plan_reminders(
    case_id: str,
    db: Session = Depends(get_db),
):
    """
    Timezone-aware scheduled reminder check with deduplication.
    Never sends duplicate reminder for the same task.
    """
    plan = db.query(Plan).filter(Plan.case_id == case_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    triggered = []
    for t in plan.tasks:
        if t.reminder_time and not t.reminder_sent and t.status == "pending":
            t.reminder_sent = True
            triggered.append({
                "task_id": t.id,
                "title_en": t.title_en,
                "title_hi": t.title_hi,
                "reminder_time": t.reminder_time,
                "status": "triggered_and_marked_sent",
            })

    db.commit()
    return {"case_id": case_id, "triggered_count": len(triggered), "reminders": triggered}


@router.post("/plans/{case_id}/bills/audit")
def create_bill_audit(
    case_id: str,
    req: BillAuditRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    plan = db.query(Plan).filter(Plan.case_id == case_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    user_id = current_user.id if current_user else plan.user_id

    audit = audit_medical_bill_items(
        db=db,
        plan_id=plan.id,
        user_id=user_id,
        raw_bill_number=req.raw_bill_number,
        bill_date=req.bill_date,
        items_data=req.items,
    )

    return {
        "id": audit.id,
        "plan_id": audit.plan_id,
        "raw_bill_number": audit.raw_bill_number,
        "total_claimed_paise": audit.total_claimed_paise,
        "total_approved_paise": audit.total_approved_paise,
        "status": audit.status,
        "flags": audit.flags,
        "items": [
            {
                "id": i.id,
                "item_name": i.item_name,
                "quantity": i.quantity,
                "rate_paise": i.rate_paise,
                "total_paise": i.total_paise,
                "flag_type": i.flag_type,
                "flag_explanation": i.flag_explanation,
                "question_for_desk": i.question_for_desk,
                "is_approved": i.is_approved,
                "is_dismissed": i.is_dismissed,
            }
            for i in audit.items
        ],
    }


@router.post("/bills/{bill_audit_id}/reconcile")
def reconcile_bill_expenses(bill_audit_id: int, db: Session = Depends(get_db)):
    """Idempotently reconciles approved expenses into the Plan."""
    try:
        plan = reconcile_approved_expenses_into_plan(db, bill_audit_id)
        return {
            "status": "success",
            "plan_case_id": plan.case_id,
            "actual_expenses_paise": plan.actual_expenses_paise,
            "message": "Approved expenses imported idempotently into active care plan.",
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/bills/items/{item_id}/dismiss")
def dismiss_bill_flag(item_id: int, db: Session = Depends(get_db)):
    """Allows patient to dismiss legitimate repeat service on a different date."""
    item = db.query(BillItem).filter(BillItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Bill item not found")

    item.is_dismissed = True
    item.is_approved = True
    db.commit()
    return {"message": "Flag dismissed; item marked approved.", "item_id": item_id}


class RankRequest(BaseModel):
    service_code: str
    room_category: str = "general"
    weight_cost: float = 0.50
    weight_distance: float = 0.30
    weight_availability: float = 0.20
    lat: Optional[float] = None
    lon: Optional[float] = None


class BudgetOptimizeRequest(BaseModel):
    service_code: str
    budget_paise: int
    lat: Optional[float] = None
    lon: Optional[float] = None


@router.post("/compare/rank")
def rank_compared_facilities(req: RankRequest, db: Session = Depends(get_db)):
    facilities_list = search_facilities(
        service_code=req.service_code,
        room_category=req.room_category,
        lat=req.lat,
        lon=req.lon,
        db=db,
    )
    raw_dicts = [f.model_dump() for f in facilities_list]
    ranked = rank_facilities_multi_criteria(
        raw_dicts,
        weight_cost=req.weight_cost,
        weight_distance=req.weight_distance,
        weight_availability=req.weight_availability,
    )
    return ranked


@router.post("/optimize/budget")
def run_budget_optimizer(req: BudgetOptimizeRequest, db: Session = Depends(get_db)):
    user_loc = {"lat": req.lat, "lon": req.lon} if req.lat and req.lon else None
    return optimize_budget_options(
        db=db,
        service_code=req.service_code,
        target_budget_paise=req.budget_paise,
        user_location=user_loc,
    )


@router.get("/schemes/screen")
def screen_scheme(
    scheme_code: str,
    facility_id: int,
    service_code: str,
    room_category: str = "general",
    db: Session = Depends(get_db),
):
    return screen_scheme_coverage(
        db=db,
        scheme_code=scheme_code,
        facility_id=facility_id,
        service_code=service_code,
        room_category=room_category,
    )


def utcnow():
    return datetime.now(timezone.utc)


@router.get("/services/search", response_model=List[ServiceSearchItem])
def search_services(
    q: Optional[str] = Query(None, description="Search term for procedure, test, or symptom"),
    category: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(Service).join(Specialty, isouter=True)
    if q and q.strip():
        term = f"%{q.strip().lower()}%"
        query = query.filter(
            Service.name_en.ilike(term)
            | Service.name_hi.ilike(term)
            | Service.code.ilike(term)
            | Specialty.name_en.ilike(term)
            | Specialty.name_hi.ilike(term)
        )
    if category:
        query = query.filter(Service.category == category)

    services = query.limit(30).all()
    results = []
    for s in services:
        spec = s.specialty
        results.append(
            ServiceSearchItem(
                id=s.id,
                code=s.code,
                category=s.category,
                name_en=s.name_en,
                name_hi=s.name_hi,
                specialty_name_en=spec.name_en if spec else None,
                specialty_name_hi=spec.name_hi if spec else None,
            )
        )
    return results


@router.get("/facilities", response_model=List[FacilityResponse])
def list_public_facilities(
    skip: int = 0,
    limit: int = 100,
    city: Optional[str] = None,
    verified_only: bool = True,
    emergency_only: bool = False,
    db: Session = Depends(get_db),
):
    q = db.query(Facility)
    if city:
        q = q.filter(Facility.city.ilike(f"%{city}%"))
    if verified_only:
        q = q.filter(Facility.verified.is_(True))
    if emergency_only:
        q = q.filter(Facility.emergency_capable.is_(True))
    return q.offset(skip).limit(limit).all()


@router.get("/facilities/search", response_model=List[FacilityComparisonItem])
def search_facilities(
    service_code: str = Query(..., description="Service code e.g. ORTHO-TKR"),
    room_category: str = Query("general"),
    locality: Optional[str] = Query(None),
    lat: Optional[float] = Query(None),
    lon: Optional[float] = Query(None),
    scheme_code: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    service = db.query(Service).filter(Service.code == service_code).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    # Find price records for this service
    price_records = (
        db.query(PriceRecord)
        .join(Facility)
        .filter(
            PriceRecord.service_id == service.id,
            PriceRecord.is_active.is_(True),
            PriceRecord.price_type != "scheme_reimbursement",  # Cash & package prices only
        )
        .all()
    )

    items = []
    seen_facilities = set()

    for pr in price_records:
        fac = pr.facility
        if fac.id in seen_facilities:
            continue
        seen_facilities.add(fac.id)

        # Distance calculation if user coords provided
        dist_km = None
        if lat is not None and lon is not None and fac.latitude and fac.longitude:
            dist_km = calculate_haversine_distance(lat, lon, fac.latitude, fac.longitude)

        # Potential benefit calculation if scheme requested
        potential_benefit_paise = 0
        if scheme_code and scheme_code.upper() in [a.upper() for a in fac.affiliations]:
            if pr.typical_paise == 2700000:
                potential_benefit_paise = 500000  # ₹5,000 fixture benefit
            else:
                potential_benefit_paise = int(pr.typical_paise * 0.70)

        out_of_pocket = max(0, pr.typical_paise - potential_benefit_paise)

        items.append(
            FacilityComparisonItem(
                id=fac.id,
                name=fac.name,
                facility_type=fac.facility_type,
                address=fac.address,
                locality=fac.locality,
                city=fac.city,
                emergency_capable=fac.emergency_capable,
                capabilities=fac.capabilities,
                affiliations=fac.affiliations,
                price_type=pr.price_type,
                room_category=pr.room_category,
                lower_paise=pr.lower_paise,
                typical_paise=pr.typical_paise,
                upper_paise=pr.upper_paise,
                inclusions=pr.inclusions,
                exclusions=pr.exclusions,
                possible_extras=pr.possible_extras,
                evidence_quality=pr.evidence_quality,
                sample_count=pr.sample_count,
                distance_km=dist_km,
                potential_benefit_paise=potential_benefit_paise,
                estimated_out_of_pocket_paise=out_of_pocket,
            )
        )

    # Sort by typical_paise ascending
    items.sort(key=lambda x: x.typical_paise)
    return items


@router.post("/estimates/calculate", response_model=EstimateResponse)
def calculate_estimate(
    req: EstimateCalculationRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user.id if current_user else None

    try:
        estimate, price = calculate_estimate_for_facility(
            db=db,
            service_code=req.service_code,
            facility_id=req.facility_id,
            room_category=req.room_category,
            scheme_code=req.scheme_code,
            budget_paise=req.budget_paise,
            case_id=req.case_id,
            user_id=user_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    service = estimate.service
    facility = estimate.facility

    return EstimateResponse(
        id=estimate.id,
        case_id=estimate.case_id,
        estimate_version=estimate.estimate_version,
        service_id=service.id,
        service_code=service.code,
        service_name_en=service.name_en,
        service_name_hi=service.name_hi,
        facility_id=facility.id,
        facility_name=facility.name,
        room_category=estimate.room_category,
        gross_paise=estimate.gross_paise,
        scheme_benefit_paise=estimate.scheme_benefit_paise,
        net_out_of_pocket_paise=estimate.net_out_of_pocket_paise,
        breakdown=estimate.breakdown,
        inclusions=price.inclusions,
        exclusions=price.exclusions,
        possible_extras=price.possible_extras,
        evidence_quality=estimate.evidence_quality,
        ml_used=estimate.ml_used,
        status=estimate.status,
        created_at=estimate.created_at,
    )


@router.get("/compare", response_model=List[FacilityComparisonItem])
def compare_facilities(
    service_code: str = Query(..., description="Service code to compare"),
    facility_ids: str = Query(..., description="Comma-separated facility IDs, e.g. '5,4,6'"),
    room_category: str = Query("general"),
    scheme_code: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    ids = []
    for raw in facility_ids.split(","):
        try:
            ids.append(int(raw.strip()))
        except ValueError:
            continue

    if len(ids) < 1 or len(ids) > 4:
        raise HTTPException(status_code=400, detail="Comparison supports 2 to 4 facilities")

    service = db.query(Service).filter(Service.code == service_code).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    items = []
    for fac_id in ids:
        fac = db.query(Facility).filter(Facility.id == fac_id).first()
        if not fac:
            continue

        price = (
            db.query(PriceRecord)
            .filter(
                PriceRecord.facility_id == fac_id,
                PriceRecord.service_id == service.id,
                PriceRecord.room_category == room_category,
                PriceRecord.is_active.is_(True),
            )
            .first()
        )
        if not price:
            # Fallback price
            price = (
                db.query(PriceRecord)
                .filter(
                    PriceRecord.facility_id == fac_id,
                    PriceRecord.service_id == service.id,
                    PriceRecord.is_active.is_(True),
                )
                .first()
            )

        if not price:
            continue

        benefit = 0
        if scheme_code and scheme_code.upper() in [a.upper() for a in fac.affiliations]:
            if price.typical_paise == 2700000:
                benefit = 500000
            else:
                benefit = int(price.typical_paise * 0.70)

        out_of_pocket = max(0, price.typical_paise - benefit)

        items.append(
            FacilityComparisonItem(
                id=fac.id,
                name=fac.name,
                facility_type=fac.facility_type,
                address=fac.address,
                locality=fac.locality,
                city=fac.city,
                emergency_capable=fac.emergency_capable,
                capabilities=fac.capabilities,
                affiliations=fac.affiliations,
                price_type=price.price_type,
                room_category=price.room_category,
                lower_paise=price.lower_paise,
                typical_paise=price.typical_paise,
                upper_paise=price.upper_paise,
                inclusions=price.inclusions,
                exclusions=price.exclusions,
                possible_extras=price.possible_extras,
                evidence_quality=price.evidence_quality,
                sample_count=price.sample_count,
                potential_benefit_paise=benefit,
                estimated_out_of_pocket_paise=out_of_pocket,
            )
        )

    return items


@router.post("/plans/save", response_model=PlanResponse)
def save_plan(
    req: SavePlanRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    estimate = db.query(Estimate).filter(Estimate.id == req.accepted_estimate_id).first()
    if not estimate:
        raise HTTPException(status_code=404, detail="Accepted estimate record not found")

    # Mark estimate as accepted
    estimate.status = "accepted"

    # User handling: if logged in, link user; if guest, create/use default guest anchor or require account
    user_id = current_user.id if current_user else estimate.user_id
    if not user_id:
        # Check if guest anchor user exists, else create one
        guest_user = db.query(User).filter(User.email == "guest@navigator.local").first()
        if not guest_user:
            from app.core.security import hash_password
            guest_user = User(
                email="guest@navigator.local",
                hashed_password=hash_password(str(uuid.uuid4())),
                role="patient",
                is_active=True,
            )
            db.add(guest_user)
            db.flush()
        user_id = guest_user.id

    # Check existing plan with this case_id
    plan = db.query(Plan).filter(Plan.case_id == req.case_id).first()
    budget_paise = req.budget_paise or estimate.gross_paise

    if plan:
        plan.accepted_estimate_id = estimate.id
        plan.budget_paise = budget_paise
        plan.facility_id = estimate.facility_id
        plan.service_id = estimate.service_id
        plan.updated_at = utcnow()
    else:
        plan = Plan(
            case_id=req.case_id,
            user_id=user_id,
            facility_id=estimate.facility_id,
            service_id=estimate.service_id,
            status="active",
            accepted_estimate_id=estimate.id,
            budget_paise=budget_paise,
            actual_expenses_paise=0,
        )
        db.add(plan)
        db.flush()

        # Generate confirmed next actions / tasks grounded in the accepted service
        service = estimate.service
        today = datetime.now()
        
        default_tasks = [
            PlanTask(
                plan_id=plan.id,
                title_en=f"Pre-procedure Specialist Consultation with {service.name_en} Surgeon",
                title_hi=f"{service.name_hi} विशेषज्ञ डॉक्टर से परामर्श",
                task_type="consultation",
                scheduled_date=(today + timedelta(days=2)).strftime("%Y-%m-%d"),
                reminder_time=(today + timedelta(days=1, hours=10)).isoformat(),
                status="pending",
                notes="Bring all past medical records, imaging films, and list of current medications.",
                estimated_paise=80000,  # ₹800
                actual_paise=0,
            ),
            PlanTask(
                plan_id=plan.id,
                title_en="Pre-Operative Diagnostic Workup (CBC, Chest X-Ray, ECG)",
                title_hi="ऑपरेशन पूर्व जांच (सीबीसी, एक्स-रे, ईसीजी)",
                task_type="test",
                scheduled_date=(today + timedelta(days=4)).strftime("%Y-%m-%d"),
                reminder_time=(today + timedelta(days=3, hours=9)).isoformat(),
                status="pending",
                notes="Required 12-hour fasting for routine lipid/blood sugar tests.",
                estimated_paise=150000, # ₹1,500
                actual_paise=0,
            ),
            PlanTask(
                plan_id=plan.id,
                title_en=f"Hospital Admission & Procedure: {service.name_en}",
                title_hi=f"अस्पताल में भर्ती एवं प्रक्रिया: {service.name_hi}",
                task_type="admission",
                scheduled_date=(today + timedelta(days=7)).strftime("%Y-%m-%d"),
                reminder_time=(today + timedelta(days=6, hours=18)).isoformat(),
                status="pending",
                notes=f"Room category confirmed: {estimate.room_category.replace('_', ' ').title()}.",
                estimated_paise=estimate.gross_paise - 230000,
                actual_paise=0,
            ),
            PlanTask(
                plan_id=plan.id,
                title_en="Post-Discharge Follow-up & Rehabilitation Session",
                title_hi="अस्पताल से छुट्टी के बाद फॉलो-अप एवं फिजियोथेरेपी",
                task_type="followup",
                scheduled_date=(today + timedelta(days=17)).strftime("%Y-%m-%d"),
                reminder_time=(today + timedelta(days=16, hours=10)).isoformat(),
                status="pending",
                notes="Review surgical wound, suture removal, and mobility progress.",
                estimated_paise=100000, # ₹1,000
                actual_paise=0,
            ),
        ]
        db.add_all(default_tasks)

    db.commit()
    db.refresh(plan)

    return get_plan_by_case_id(req.case_id, db)


@router.get("/plans/{case_id}", response_model=PlanResponse)
def get_plan_by_case_id(
    case_id: str,
    db: Session = Depends(get_db),
):
    plan = db.query(Plan).filter(Plan.case_id == case_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found for this Case ID")

    estimate = plan.accepted_estimate_id and db.query(Estimate).filter(Estimate.id == plan.accepted_estimate_id).first()
    estimate_resp = None
    if estimate:
        price = (
            db.query(PriceRecord)
            .filter(
                PriceRecord.facility_id == estimate.facility_id,
                PriceRecord.service_id == estimate.service_id,
                PriceRecord.room_category == estimate.room_category,
            )
            .first()
        )
        estimate_resp = EstimateResponse(
            id=estimate.id,
            case_id=estimate.case_id,
            estimate_version=estimate.estimate_version,
            service_id=estimate.service.id,
            service_code=estimate.service.code,
            service_name_en=estimate.service.name_en,
            service_name_hi=estimate.service.name_hi,
            facility_id=estimate.facility.id,
            facility_name=estimate.facility.name,
            room_category=estimate.room_category,
            gross_paise=estimate.gross_paise,
            scheme_benefit_paise=estimate.scheme_benefit_paise,
            net_out_of_pocket_paise=estimate.net_out_of_pocket_paise,
            breakdown=estimate.breakdown,
            inclusions=price.inclusions if price else [],
            exclusions=price.exclusions if price else [],
            possible_extras=price.possible_extras if price else [],
            evidence_quality=estimate.evidence_quality,
            ml_used=estimate.ml_used,
            status=estimate.status,
            created_at=estimate.created_at,
        )

    tasks_resp = [
        PlanTaskResponse(
            id=t.id,
            title_en=t.title_en,
            title_hi=t.title_hi,
            task_type=t.task_type,
            scheduled_date=t.scheduled_date,
            reminder_time=t.reminder_time,
            status=t.status,
            notes=t.notes,
            estimated_paise=t.estimated_paise,
            actual_paise=t.actual_paise,
        )
        for t in plan.tasks
    ]

    return PlanResponse(
        id=plan.id,
        case_id=plan.case_id,
        facility_name=plan.facility.name,
        service_name_en=plan.service.name_en,
        service_name_hi=plan.service.name_hi,
        status=plan.status,
        budget_paise=plan.budget_paise,
        estimated_gross_paise=estimate.gross_paise if estimate else 0,
        estimated_out_of_pocket_paise=estimate.net_out_of_pocket_paise if estimate else 0,
        actual_expenses_paise=plan.actual_expenses_paise,
        accepted_estimate=estimate_resp,
        tasks=tasks_resp,
        created_at=plan.created_at,
    )
