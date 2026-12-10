
import os
import httpx

from fastapi import HTTPException
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).with_name(".env"))

VERIFY_URL = (
    "https://challenges.cloudflare.com/"
    "turnstile/v0/siteverify"
)


def verify_captcha(token: str):

    secret = os.getenv("TURNSTILE_SECRET_KEY", "")

    if not secret:
        raise HTTPException(
            status_code=503,
            detail="CAPTCHA is not configured."
        )

    if not token:
        raise HTTPException(
            status_code=400,
            detail="Please complete the security check."
        )

    try:
        response = httpx.post(
            VERIFY_URL,
            data={
                "secret": secret,
                "response": token
            },
            timeout=10.0
        )

        response.raise_for_status()
        result = response.json()

    except (httpx.HTTPError, ValueError):
        raise HTTPException(
            status_code=503,
            detail="Security verification unavailable."
        )

    if not result.get("success"):
        raise HTTPException(
            status_code=400,
            detail="Security verification failed."
        )

    return True
