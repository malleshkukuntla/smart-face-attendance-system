import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _b(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _path(name, default):
    p = Path(os.getenv(name, default))
    return str(p if p.is_absolute() else BASE_DIR / p)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret-key-change-me-please-0001")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-only-jwt-secret-key-change-me-0002")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.getenv("JWT_EXPIRES_MINUTES", "120")))
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL") or f"sqlite:///{(BASE_DIR / 'instance' / 'attendance.db').as_posix()}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = 12 * 1024 * 1024
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
    BIOMETRIC_KEY = os.getenv("BIOMETRIC_KEY", "")
    YUNET_MODEL_PATH = _path("YUNET_MODEL_PATH", "models_onnx/face_detection_yunet_2023mar.onnx")
    SFACE_MODEL_PATH = _path("SFACE_MODEL_PATH", "models_onnx/face_recognition_sface_2021dec.onnx")
    BACKUP_DIR = _path("BACKUP_DIR", "backups")
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM = os.getenv("SMTP_FROM", "")
    SMTP_USE_TLS = _b("SMTP_USE_TLS", True)
    REQUIRE_EMAIL_VERIFICATION = _b("REQUIRE_EMAIL_VERIFICATION", False)
    RATE_LIMIT_ENABLED = True
    TESTING = False
