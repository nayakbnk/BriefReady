import os
from typing import List

from dotenv import load_dotenv

load_dotenv(override=False)


def _read_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    APP_ENV: str = os.getenv("APP_ENV", "development").strip().lower()
    DEBUG: bool = APP_ENV == "development" and _read_bool("FLASK_DEBUG", False)
    HOST: str = os.getenv("FLASK_HOST", "127.0.0.1")
    PORT: int = int(os.getenv("FLASK_PORT", "5000"))
    MAX_CONTENT_LENGTH: int = 256 * 1024
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "").strip().lower()
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "").strip()
    LLM_MODEL: str = os.getenv("LLM_MODEL", "").strip()
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "").strip()
    LLM_TIMEOUT_SECONDS: str = os.getenv("LLM_TIMEOUT_SECONDS", "30").strip()
    CORS_ORIGINS: List[str] = [
        origin.strip()
        for origin in os.getenv(
            "FRONTEND_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ]
