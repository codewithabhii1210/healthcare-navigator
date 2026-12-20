from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class FacilityBase(BaseModel):
    name: str = Field(..., min_length=2)
    facility_type: str = Field(..., pattern="^(hospital|clinic|diagnostic_center)$")
    address: str
    locality: Optional[str] = None
    city: str = "Bhopal"
    pincode: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    phone: Optional[str] = None
    emergency_capable: bool = False
    capabilities: List[str] = []
    affiliations: List[str] = []
    verified: bool = True


class FacilityCreate(FacilityBase):
    source_id: Optional[int] = None


class FacilityUpdate(BaseModel):
    name: Optional[str] = None
    facility_type: Optional[str] = None
    address: Optional[str] = None
    locality: Optional[str] = None
    city: Optional[str] = None
    pincode: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    phone: Optional[str] = None
    emergency_capable: Optional[bool] = None
    capabilities: Optional[List[str]] = None
    affiliations: Optional[List[str]] = None
    verified: Optional[bool] = None


class FacilityResponse(FacilityBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime


class ServiceBase(BaseModel):
    code: str
    specialty_id: Optional[int] = None
    category: str = Field(..., pattern="^(consultation|test|procedure|treatment|package)$")
    name_en: str
    name_hi: str
    description_en: Optional[str] = None
    description_hi: Optional[str] = None


class ServiceCreate(ServiceBase):
    pass


class ServiceUpdate(BaseModel):
    category: Optional[str] = None
    name_en: Optional[str] = None
    name_hi: Optional[str] = None
    description_en: Optional[str] = None
    description_hi: Optional[str] = None


class ServiceResponse(ServiceBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class PriceRecordBase(BaseModel):
    facility_id: int
    service_id: int
    price_type: str = "cash_indicative"
    room_category: str = "general"
    lower_paise: int = Field(..., ge=0)
    typical_paise: int = Field(..., ge=0)
    upper_paise: int = Field(..., ge=0)
    inclusions: List[str] = []
    exclusions: List[str] = []
    possible_extras: List[str] = []
    evidence_quality: str = "indicative"
    sample_count: int = 1
    is_active: bool = True


class PriceRecordCreate(PriceRecordBase):
    source_id: Optional[int] = None


class PriceRecordUpdate(BaseModel):
    price_type: Optional[str] = None
    room_category: Optional[str] = None
    lower_paise: Optional[int] = None
    typical_paise: Optional[int] = None
    upper_paise: Optional[int] = None
    inclusions: Optional[List[str]] = None
    exclusions: Optional[List[str]] = None
    possible_extras: Optional[List[str]] = None
    evidence_quality: Optional[str] = None
    is_active: Optional[bool] = None


class PriceRecordResponse(PriceRecordBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime


class SchemeBase(BaseModel):
    code: str
    name_en: str
    name_hi: str
    scheme_type: str = "government"
    official_portal_url: str
    effective_from: Optional[str] = None
    effective_to: Optional[str] = None
    rules: Dict[str, Any] = {}
    is_active: bool = True


class SchemeCreate(SchemeBase):
    source_id: Optional[int] = None


class SchemeUpdate(BaseModel):
    name_en: Optional[str] = None
    name_hi: Optional[str] = None
    official_portal_url: Optional[str] = None
    rules: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class SchemeResponse(SchemeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: Optional[int] = None


class SourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_key: str
    source_name: str
    source_url: str
    license: str
    geographic_scope: str
    retrieval_time: Optional[datetime] = None
    effective_from: Optional[str] = None
    effective_to: Optional[str] = None
    refresh_schedule: str
    limitations: str
    record_count: int
    last_sync_status: str
    last_error: Optional[str] = None
    updated_at: datetime
