from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel


class ServiceSearchItem(BaseModel):
    id: int
    code: str
    category: str
    name_en: str
    name_hi: str
    specialty_name_en: Optional[str] = None
    specialty_name_hi: Optional[str] = None


class FacilityComparisonItem(BaseModel):
    id: int
    name: str
    facility_type: str
    address: str
    locality: Optional[str] = None
    city: str
    emergency_capable: bool
    capabilities: List[str] = []
    affiliations: List[str] = []
    price_type: str
    room_category: str
    lower_paise: int
    typical_paise: int
    upper_paise: int
    inclusions: List[str] = []
    exclusions: List[str] = []
    possible_extras: List[Dict[str, Any]] = []
    evidence_quality: str
    sample_count: int
    distance_km: Optional[float] = None
    potential_benefit_paise: int = 0
    estimated_out_of_pocket_paise: int = 0


class EstimateCalculationRequest(BaseModel):
    case_id: Optional[str] = None
    service_code: str
    facility_id: int
    room_category: str = "general"
    budget_paise: Optional[int] = None
    scheme_code: Optional[str] = None  # 'PMJAY', 'CGHS', or None
    user_location: Optional[Dict[str, float]] = None  # {"lat": 23.23, "lon": 77.43}


class EstimateResponse(BaseModel):
    id: int
    case_id: str
    estimate_version: int
    service_id: int
    service_code: str
    service_name_en: str
    service_name_hi: str
    facility_id: int
    facility_name: str
    room_category: str
    gross_paise: int
    scheme_benefit_paise: int
    net_out_of_pocket_paise: int
    breakdown: Dict[str, Any]
    inclusions: List[str]
    exclusions: List[str]
    possible_extras: List[Dict[str, Any]]
    evidence_quality: str
    ml_used: bool = False
    ml_predicted_paise: Optional[int] = None
    ml_baseline_paise: Optional[int] = None
    status: str
    created_at: datetime


class SavePlanRequest(BaseModel):
    case_id: str
    accepted_estimate_id: int
    budget_paise: Optional[int] = None


class PlanTaskResponse(BaseModel):
    id: int
    title_en: str
    title_hi: str
    task_type: str
    scheduled_date: Optional[str] = None
    reminder_time: Optional[str] = None
    status: str
    notes: Optional[str] = None
    estimated_paise: int
    actual_paise: int


class PlanResponse(BaseModel):
    id: int
    case_id: str
    facility_name: str
    service_name_en: str
    service_name_hi: str
    status: str
    budget_paise: int
    estimated_gross_paise: int
    estimated_out_of_pocket_paise: int
    actual_expenses_paise: int
    accepted_estimate: Optional[EstimateResponse] = None
    tasks: List[PlanTaskResponse] = []
    created_at: datetime
