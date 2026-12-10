
import os
import secrets

from pathlib import Path
from dotenv import load_dotenv

from fastapi import (
    APIRouter,
    Header,
    HTTPException
)

from worker import process_automation
from email_service import email_enabled

load_dotenv(Path(__file__).with_name(".env"))

router = APIRouter(tags=["Automation Scheduler"])


@router.post("/automation/run")
def run_automation(
    x_scheduler_secret: str = Header(default="")
):

    expected_secret = os.getenv(
        "SCHEDULER_SECRET", ""
    )

    if not expected_secret:
        raise HTTPException(
            status_code=503,
            detail="Scheduler is not configured."
        )

    if not secrets.compare_digest(
        x_scheduler_secret,
        expected_secret
    ):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized scheduler."
        )

    if not email_enabled():
        return {
            "success": True,
            "status": "Disabled",
            "message": "Email automation is disabled."
        }

    try:
        results = process_automation()

        return {
            "success": True,
            "status": "Completed",
            "results": results
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Automation processing failed."
        )
