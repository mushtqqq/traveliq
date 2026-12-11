
import os

from pathlib import Path
from dotenv import load_dotenv
from slowapi import Limiter
from slowapi.util import get_remote_address

load_dotenv(Path(__file__).with_name(".env"))

ENVIRONMENT = os.getenv(
    "APP_ENV", "development"
).strip().lower()

STORAGE_URI = os.getenv(
    "RATE_LIMIT_STORAGE_URI", "memory://"
).strip()

if ENVIRONMENT == "production":
    if not STORAGE_URI.startswith(
        ("redis://", "rediss://")
    ):
        raise RuntimeError(
            "Production requires Redis rate-limit storage."
        )

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=STORAGE_URI,
    strategy="moving-window",
    headers_enabled=False,
    swallow_errors=False
)
