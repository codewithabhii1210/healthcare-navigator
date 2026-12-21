from fastapi import FastAPI, Response
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.v1.auth import router as auth_router
from app.api.v1.admin import router as admin_router
from app.api.v1.journey import router as journey_router
from app.api.v1.speech import router as speech_router
from app.api.v1.assistant import router as assistant_router
from app.api.v1.documents import router as documents_router
from app.api.v1.ml1 import router as ml1_router

app = FastAPI(
    title="Healthcare Navigator & Medical Cost Optimizer API",
    description="Transparent, bilingual healthcare navigation and medical cost optimization for Tier 2/3 Indian cities.",
    version="1.0.0",
    docs_url="/docs" if settings.APP_DEBUG else None,
    redoc_url="/redoc" if settings.APP_DEBUG else None,
)

# CORS configuration - supports loopback, local IPs, and all dev ports
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Mount versioned API routes
app.include_router(auth_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(journey_router, prefix="/api/v1")
app.include_router(speech_router, prefix="/api/v1")
app.include_router(assistant_router, prefix="/api/v1")
app.include_router(documents_router, prefix="/api/v1")
app.include_router(ml1_router, prefix="/api/v1")


@app.get("/health")
def healthcheck():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "env": settings.APP_ENV,
    }


@app.get("/")
def root():
    return RedirectResponse(url="/docs" if settings.APP_DEBUG else "/health")


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.get("/api/v1/health")
def api_healthcheck():
    return {
        "status": "healthy",
        "version": "1.0.0",
        "speech_fallback": settings.SPEECH_FALLBACK_PROVIDER,
        "ocr_available": True,
    }
