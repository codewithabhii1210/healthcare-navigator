import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    APP_NAME: str = "healthcare-navigator"
    APP_BASE_URL: str = "http://localhost:5173"
    API_BASE_URL: str = "http://localhost:8000/api/v1"

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    DATABASE_ECHO: bool = False

    @property
    def db_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        # Default to absolute path for healthcare.db in backend folder
        backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        db_path = os.path.join(backend_dir, "healthcare.db").replace("\\", "/")
        return f"sqlite:///{db_path}"

    # Security
    SESSION_SECRET: str = "dev-insecure-secret-please-change-to-64-char-random-key"
    SESSION_COOKIE_NAME: str = "hcn_session"
    SESSION_MAX_AGE_SECONDS: int = 43200  # 12 hours
    CSRF_SECRET: str = "dev-csrf-secret-change-to-32-byte-hex"
    CSRF_COOKIE_NAME: str = "hcn_csrf"
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "Lax"

    # Rate limiting (requests per window)
    RATE_LIMIT_AUTH_PER_MIN: int = 10
    RATE_LIMIT_API_PER_MIN: int = 120
    RATE_LIMIT_SPEECH_PER_MIN: int = 20
    RATE_LIMIT_UPLOAD_PER_HOUR: int = 30

    # File uploads
    UPLOAD_MAX_BYTES: int = 10 * 1024 * 1024  # 10 MB
    UPLOAD_DIR: str = "./uploads"

    # Speech fallback
    SPEECH_FALLBACK_PROVIDER: str = "vosk"
    VOSK_MODEL_DIR: str = "./models"
    VOSK_MODEL_HI: str = "vosk-model-small-hi-0.22"
    VOSK_MODEL_EN: str = "vosk-model-small-en-in-0.4"
    SPEECH_EXTERNAL_PROVIDER_ENABLED: bool = False

    # OCR
    TESSERACT_CMD: str = "tesseract"
    TESSERACT_LANGS: str = "hin+eng"

    # MongoDB Atlas (SECONDARY store only — chat history; empty = disabled).
    # Primary data stays in SQLAlchemy/SQLite/PostgreSQL. The chat feature
    # degrades honestly (no history) when this is unset or unreachable.
    MONGODB_URI: str = ""
    MONGODB_DB: str = "healthcare_navigator"

    # Public APIs
    OSM_USER_AGENT: str = "healthcare-navigator/1.0"
    NOMINATIM_USER_AGENT: str = "healthcare-navigator/1.0"

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


settings = Settings()
