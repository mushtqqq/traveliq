
import os
from datetime import date

from captcha import verify_captcha

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request
)

from sqlalchemy.orm import Session

from pydantic import (
    BaseModel,
    Field,
    EmailStr,
    ConfigDict
)

from slowapi import Limiter
from slowapi.util import get_remote_address

from database import get_db

from models import (
    Enquiry,
    Agency,
    AgencySettings
)

from automation import queue_enquiry_automation


router = APIRouter(tags=["Public Enquiry"])

limiter = Limiter(key_func=get_remote_address)


# ==========================================
# PUBLIC ENQUIRY SCHEMA
# ==========================================

class PublicEnquiryRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
        allow_inf_nan=False
    )

    name: str = Field(
        min_length=2,
        max_length=100
    )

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

    travellers: int = Field(
        ge=1,
        le=100
    )

    budget: float = Field(
        gt=0,
        le=100000000
    )

    travel_date: date | None = None

    consent: bool

    captcha_token: str = Field(
        min_length=1,
        max_length=2048
    )


# ==========================================
# PUBLIC PORTAL AVAILABILITY
# ==========================================

def check_public_enabled():

    if os.getenv(
        "PUBLIC_ENQUIRY_ENABLED",
        "false"
    ).lower() != "true":

        raise HTTPException(
            status_code=503,
            detail="Public enquiries are temporarily unavailable."
        )


# ==========================================
# FIND ACTIVE AGENCY
# ==========================================

def find_agency(db, agency_slug):

    agency = db.query(Agency).filter(
        Agency.slug == agency_slug,
        Agency.is_active.is_(True)
    ).first()

    if not agency:

        raise HTTPException(
            status_code=404,
            detail="Travel agency not found"
        )

    return agency


# ==========================================
# PUBLIC AGENCY PROFILE
# ==========================================

@router.get("/public/agencies/{agency_slug}")
@limiter.limit("30/minute")
def get_public_agency(
    request: Request,
    agency_slug: str,
    db: Session = Depends(get_db)
):

    check_public_enabled()

    agency = find_agency(
        db,
        agency_slug
    )

    settings = db.query(AgencySettings).filter(
        AgencySettings.agency_id == agency.id
    ).first()

    return {
        "agency_name": (
            settings.agency_name
            if settings else agency.name
        ),

        "agency_slug": agency.slug,

        "tagline": (
            settings.tagline
            if settings else "Your Travel Partner"
        ),

        "logo_url": (
            settings.logo_url
            if settings else ""
        ),

        "brand_color": (
            settings.brand_color
            if settings else "#0d9488"
        ),

        "website": (
            settings.website
            if settings else ""
        )
    }


# ==========================================
# SUBMIT AGENCY-SPECIFIC ENQUIRY
# ==========================================

@router.post(
    "/public/enquiries/{agency_slug}",
    status_code=201
)
@limiter.limit("5/minute")
def create_public_enquiry(
    request: Request,
    agency_slug: str,
    data: PublicEnquiryRequest,
    db: Session = Depends(get_db)
):

    check_public_enabled()

    agency = find_agency(
        db,
        agency_slug
    )

    if not data.consent:

        raise HTTPException(
            status_code=400,
            detail="Consent is required."
        )

    if (
        data.travel_date
        and data.travel_date < date.today()
    ):

        raise HTTPException(
            status_code=400,
            detail="Travel date cannot be in the past."
        )

    # CAPTCHA verification
    verify_captcha(data.captcha_token)

    try:

        enquiry = Enquiry(

            agency_id=agency.id,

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

        queue_enquiry_automation(
            db,
            enquiry
        )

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
