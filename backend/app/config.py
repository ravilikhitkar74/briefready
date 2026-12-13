import os
from dotenv import load_dotenv

# Load variables from .env if present (does not fail if .env is missing)
load_dotenv()

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


def _parse_int(value: str | None, default: int) -> int:
    """Safely parse an integer environment variable or fall back to default."""
    if value is None or value.strip() == "":
        return default
    try:
        parsed = int(value.strip())
        return parsed if parsed > 0 else default
    except ValueError:
        return default


def _parse_origins(value: str | None) -> list[str]:
    """Parse comma-separated CORS origins into a clean list."""
    if not value or not value.strip():
        return ["http://localhost:5173", "http://localhost:3000"]
    return [origin.strip() for origin in value.split(",") if origin.strip()]


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self) -> None:
        raw_key = os.getenv("GEMINI_API_KEY", "")
        self.gemini_api_key: str | None = raw_key.strip() or None
        raw_model = os.getenv("GEMINI_MODEL", "")
        self.gemini_model: str = raw_model.strip() or DEFAULT_GEMINI_MODEL
        self.max_input_chars: int = _parse_int(os.getenv("MAX_INPUT_CHARS"), 5000)
        self.allowed_origins: list[str] = _parse_origins(os.getenv("ALLOWED_ORIGINS"))


settings = Settings()