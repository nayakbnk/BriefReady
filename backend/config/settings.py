import os
import re
from typing import List

from dotenv import load_dotenv

load_dotenv(override=False)


def parse_cors_origins(raw_origins: str) -> List[str]:
    """Parse explicit CORS origins from env config without allowing wildcards."""
    origins: List[str] = []
    for token in re.split(r"[\s,;]+", raw_origins):
        cleaned = token.strip().strip("'\"").rstrip("/")
        if cleaned and cleaned != "*":
            origins.append(cleaned)
    return origins


def _read_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _read_positive_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    try:
        parsed = int(value.strip())
    except ValueError:
        return default
    return parsed if parsed > 0 else default


class Config:
    APP_ENV: str = os.getenv("APP_ENV", "development").strip().lower()
    DEBUG: bool = APP_ENV == "development" and _read_bool("FLASK_DEBUG", False)
    HOST: str = os.getenv("FLASK_HOST", "127.0.0.1")
    PORT: int = int(os.getenv("FLASK_PORT", "5000"))
    MAX_CONTENT_LENGTH: int = 256 * 1024
    TRUST_PROXY_HEADERS: bool = APP_ENV == "production" or _read_bool(
        "TRUST_PROXY_HEADERS", False
    )
    ANALYZE_RATE_LIMIT_MAX_REQUESTS: int = _read_positive_int(
        "ANALYZE_RATE_LIMIT_MAX_REQUESTS", 10
    )
    ANALYZE_RATE_LIMIT_WINDOW_SECONDS: int = _read_positive_int(
        "ANALYZE_RATE_LIMIT_WINDOW_SECONDS", 60
    )
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "").strip().lower()
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "").strip()
    LLM_MODEL: str = os.getenv("LLM_MODEL", "").strip()
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "").strip()
    LLM_TIMEOUT_SECONDS: str = os.getenv("LLM_TIMEOUT_SECONDS", "30").strip()
    CORS_ORIGINS: List[str] = parse_cors_origins(
        os.getenv(
            "FRONTEND_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        )
    )
