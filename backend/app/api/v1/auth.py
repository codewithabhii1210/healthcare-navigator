from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    hash_password,
    verify_password,
    create_session_token,
    generate_csrf_token,
)
from app.api.deps import (
    get_current_user,
    get_optional_current_user,
    rate_limit,
)
from app.models.user import User, Consent, PatientProfile
from app.models.audit import AuditLog
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    UserResponse,
    ProfileUpdateRequest,
    ConsentRequest,
    ConsentResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def utcnow():
    return datetime.now(timezone.utc)


@router.get("/csrf")
def get_csrf(
    response: Response,
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Provides a fresh CSRF token for the frontend double-submit pattern.

    Also reports whether a valid session cookie is present, so the frontend can
    skip the unauthenticated `/auth/me` probe (which would otherwise log a 401
    in the browser console on every visit by a logged-out user).
    """
    token = generate_csrf_token()
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=token,
        max_age=settings.SESSION_MAX_AGE_SECONDS,
        httponly=False,  # readable by client JS to echo in X-CSRF-Token header
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )
    return {"csrf_token": token, "authenticated": current_user is not None}


@router.post("/register", response_model=UserResponse, dependencies=[Depends(rate_limit(10, 60))])
def register(req: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    if not req.terms_accepted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Consent to terms of service and privacy notice is required",
        )

    email = req.email.lower().strip()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists",
        )

    if req.phone:
        phone_existing = db.query(User).filter(User.phone == req.phone.strip()).first()
        if phone_existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An account with this phone number already exists",
            )

    user = User(
        email=email,
        phone=req.phone.strip() if req.phone else None,
        hashed_password=hash_password(req.password),
        role="patient",
        is_active=True,
    )
    db.add(user)
    db.flush()

    # Create profile
    profile = PatientProfile(
        user_id=user.id,
        display_name=req.display_name or email.split("@")[0],
        city=req.city or "Bhopal",
        locality=req.locality,
        preferred_language=req.preferred_language or "en",
    )
    db.add(profile)

    # Record mandatory explicit consent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", "")[:255]
    terms_consent = Consent(
        user_id=user.id,
        consent_type="terms",
        granted=True,
        ip_address=client_ip,
        user_agent=user_agent,
    )
    privacy_consent = Consent(
        user_id=user.id,
        consent_type="privacy",
        granted=True,
        ip_address=client_ip,
        user_agent=user_agent,
    )
    db.add_all([terms_consent, privacy_consent])
    db.commit()
    db.refresh(user)

    # Set session cookie
    token = create_session_token(user.id, user.role)
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=token,
        max_age=settings.SESSION_MAX_AGE_SECONDS,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )

    csrf_token = generate_csrf_token()
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=settings.SESSION_MAX_AGE_SECONDS,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )

    return user


@router.post("/login", response_model=UserResponse, dependencies=[Depends(rate_limit(10, 60))])
def login(req: LoginRequest, response: Response, db: Session = Depends(get_db)):
    identifier = req.email.lower().strip()
    user = (
        db.query(User)
        .filter((User.email == identifier) | (User.phone == identifier))
        .first()
    )

    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive",
        )

    token = create_session_token(user.id, user.role)
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=token,
        max_age=settings.SESSION_MAX_AGE_SECONDS,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )

    csrf_token = generate_csrf_token()
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=settings.SESSION_MAX_AGE_SECONDS,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )

    return user


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(key=settings.SESSION_COOKIE_NAME)
    response.delete_cookie(key=settings.CSRF_COOKIE_NAME)
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/profile", response_model=UserResponse)
def update_profile(
    req: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if not profile:
        profile = PatientProfile(user_id=current_user.id)
        db.add(profile)

    if req.display_name is not None:
        profile.display_name = req.display_name
    if req.age is not None:
        profile.age = req.age
    if req.city is not None:
        profile.city = req.city
    if req.locality is not None:
        profile.locality = req.locality
    if req.pincode is not None:
        profile.pincode = req.pincode
    if req.preferred_language is not None:
        profile.preferred_language = req.preferred_language
    if req.health_notes is not None:
        profile.health_notes = req.health_notes
    if req.default_budget_paise is not None:
        profile.default_budget_paise = req.default_budget_paise
    if req.insurance_info is not None:
        profile.insurance_info = req.insurance_info

    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/consent", response_model=ConsentResponse)
def record_consent(
    req: ConsentRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", "")[:255]

    existing = (
        db.query(Consent)
        .filter(Consent.user_id == current_user.id, Consent.consent_type == req.consent_type)
        .order_by(Consent.id.desc())
        .first()
    )

    if existing and existing.granted == req.granted:
        return existing

    consent = Consent(
        user_id=current_user.id,
        consent_type=req.consent_type,
        granted=req.granted,
        revoked_at=None if req.granted else utcnow(),
        ip_address=client_ip,
        user_agent=user_agent,
    )
    db.add(consent)
    db.commit()
    db.refresh(consent)
    return consent


@router.delete("/account")
def delete_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    response: Response = None,
):
    """Consent withdrawal and account deletion: removes user data and logs audit."""
    user_id = current_user.id
    audit = AuditLog(
        user_id=user_id,
        action="delete_account",
        entity_type="user",
        entity_id=str(user_id),
        changes={"status": "deleted"},
    )
    db.add(audit)
    db.delete(current_user)
    db.commit()

    if response:
        response.delete_cookie(key=settings.SESSION_COOKIE_NAME)
        response.delete_cookie(key=settings.CSRF_COOKIE_NAME)

    return {"message": "Account and all associated records permanently removed."}
