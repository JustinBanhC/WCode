"""Configuration loaded from the environment."""

import os

from dotenv import load_dotenv

load_dotenv()


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


class Config:
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

    # Any vision-capable Gemini model id. Override without touching code.
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

    # Lower temperature keeps the structured output stable across runs.
    GEMINI_TEMPERATURE = float(os.environ.get("GEMINI_TEMPERATURE", "0.2"))

    MAX_UPLOAD_MB = _int_env("MAX_UPLOAD_MB", 10)
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024

    # Longest edge the image is downscaled to before it is sent to Gemini.
    MAX_IMAGE_EDGE = _int_env("MAX_IMAGE_EDGE", 1536)

    ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/heic", "image/heif"}

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.environ.get(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]

    PORT = _int_env("PORT", 5001)
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
