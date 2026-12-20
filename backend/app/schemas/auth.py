from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class RegisterRequest(BaseModel):
    email: EmailStr
    phone: Optional[str] = None
    password: str = Field(..., min_length=8)
    display_name: Optional[str] = None
    city: Optional[str] = "Bhopal"
    locality: Optional[str] = None
    preferred_language: Optional[str] = "en"
    terms_accepted: bool = Field(..., description="User explicit consent to terms & privacy")


class LoginRequest(BaseModel):
    email: str
    password: str


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    display_name: Optional[str] = None
    age: Optional[int] = None
    city: str
    locality: Optional[str] = None
    pincode: Optional[str] = None
    preferred_language: str
    health_notes: Optional[str] = None
    default_budget_paise: Optional[int] = None
    insurance_info: Dict[str, Any] = {}


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    phone: Optional[str] = None
    role: str
    is_active: bool
    created_at: datetime
    profile: Optional[ProfileResponse] = None


class ProfileUpdateRequest(BaseModel):
    display_name: Optional[str] = None
    age: Optional[int] = None
    city: Optional[str] = None
    locality: Optional[str] = None
    pincode: Optional[str] = None
    preferred_language: Optional[str] = None
    health_notes: Optional[str] = None
    default_budget_paise: Optional[int] = None
    insurance_info: Optional[Dict[str, Any]] = None


class ConsentRequest(BaseModel):
    consent_type: str  # 'terms', 'privacy', 'external_speech', 'external_llm'
    granted: bool


class ConsentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    consent_type: str
    granted: bool
    granted_at: datetime
    revoked_at: Optional[datetime] = None
