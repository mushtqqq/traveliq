
import os
from datetime import date

from captcha import verify_captcha
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field, EmailStr, ConfigDict

from slowapi import Limiter
from slowapi.util import get_remote_address

from database import get_db
from models import Enquiry
from automation import queue_enquiry_automation


router = APIRouter(tags=["Public Enquiry"])

limiter = Limiter(key_func=get_remote_address)


class PublicEnquiryRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
        allow_inf_nan=False
    )

    name: str = Field(min_length=2, max_length=100)

    email: EmailStr

    phone: str = Field(
        min_length=7,
        max_length=20,
        pattern=r"^[0-9+ ()-]+$"
    )

    destination: str = Field(
        min_length=2,
        max_length=150
    )

    travellers: int = Field(ge=1, le=100)

    budget: float = Field(gt=0, le=100000000)

    travel_date: date | None = None

    consent: bool

    captcha_token: str = Field(
        min_length=1,
        max_length=2048
    )


@router.post("/public/enquiries", status_code=201)
@limiter.limit("5/minute")
def create_public_enquiry(
    request: Request,
    data: PublicEnquiryRequest,
    db: Session = Depends(get_db)
):

    if os.getenv(
        "PUBLIC_ENQUIRY_ENABLED", "false"
    ).lower() != "true":
        raise HTTPException(
            status_code=503,
            detail="Public enquiries are temporarily unavailable."
        )

    if not data.consent:
        raise HTTPException(
            status_code=400,
            detail="Consent is required."
        )

    if data.travel_date and data.travel_date < date.today():
        raise HTTPException(
            status_code=400,
            detail="Travel date cannot be in the past."
        )

    # Verify CAPTCHA before saving the enquiry
    verify_captcha(data.captcha_token)

    try:
        enquiry = Enquiry(
            name=data.name,
            email=str(data.email),
            phone=data.phone,
            destination=data.destination,
            travellers=data.travellers,
            budget=data.budget,
            travel_date=(
                data.travel_date.isoformat()
                if data.travel_date else ""
            ),
            status="New Lead"
        )

        db.add(enquiry)
        db.flush()

        queue_enquiry_automation(db, enquiry)

        db.commit()
        db.refresh(enquiry)

        return {
            "success": True,
            "reference": f"TIQ-{enquiry.id}",
            "message": (
                "Your travel enquiry has been received."
            )
        }

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to submit enquiry. Please try again."
        )
