"""Runtime settings for the QRShield API. All values can be set by environment variables."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "web"
EXTENSION_DIR = ROOT / "extension"

API_VERSION = "1.0"


def max_upload_bytes() -> int:
    return int(os.environ.get("QRSHIELD_MAX_UPLOAD_BYTES", 5 * 1024 * 1024))


def db_path() -> Path:
    raw = os.environ.get("QRSHIELD_DB", "").strip()
    if raw:
        return Path(raw)
    if os.environ.get("VERCEL"):
        return Path("/tmp/qrshield.db")
    return ROOT / "data" / "qrshield.db"


def cors_origins() -> list[str]:
    raw = os.environ.get("QRSHIELD_CORS_ORIGINS", "*")
    return [o.strip() for o in raw.split(",") if o.strip()] or ["*"]


ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/webp", "image/bmp"}
MAX_IMAGE_PIXELS = 40_000_000
MAX_PAYLOAD_CHARS = 4096
MAX_URL_CHARS = 4096
SESSION_DAYS = 14
RATE_SCAN_PER_MINUTE = int(os.environ.get("QRSHIELD_RATE_SCAN", 60))
RATE_AUTH_PER_MINUTE = int(os.environ.get("QRSHIELD_RATE_AUTH", 15))
LANGUAGES = ("en", "hi", "mr")
