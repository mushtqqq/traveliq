
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy.orm import Session

from database import get_db
from models import Agency, AgencySettings, User
from auth import get_current_user, require_admin


router = APIRouter(tags=["Agency Settings"])


class AgencyRequest(BaseModel):

    agency_name: str = Field(
        default="TravelIQ",
        min_length=1,
        max_length=150
    )

    tagline: str = Field(
        default="Your Travel Partner",
        max_length=200
    )

    email: str = Field(default="", max_length=150)
    phone: str = Field(default="", max_length=30)
    website: str = Field(default="", max_length=500)
    address: str = Field(default="", max_length=1000)

    logo_url: str = Field(default="", max_length=2000)

    brand_color: str = Field(
        default="#0d9488",
        pattern=r"^#[0-9a-fA-F]{6}$"
    )

    default_markup: float = Field(
        default=10,
        ge=0,
        le=100
    )

    default_terms: str = Field(
        default="Prices are subject to availability.",
        max_length=5000
    )


# ==========================================
# AGENCY-SPECIFIC SETTINGS
# ==========================================

def get_or_create_settings(db, agency_id):

    settings = db.query(AgencySettings).filter(
        AgencySettings.agency_id == agency_id
    ).first()

    if not settings:

        agency = db.get(Agency, agency_id)

        settings = AgencySettings(
            agency_id=agency_id,
            agency_name=agency.name,
            automation_enabled=False
        )

        db.add(settings)
        db.commit()
        db.refresh(settings)

    return settings


# ==========================================
# GET SETTINGS
# ==========================================

@router.get("/agency-settings")
def get_settings(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return get_or_create_settings(
        db,
        user.agency_id
    )


# ==========================================
# UPDATE SETTINGS
# ==========================================

@router.put("/agency-settings")
def update_settings(
    data: AgencyRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin)
):

    settings = get_or_create_settings(
        db,
        user.agency_id
    )

    for key, value in data.model_dump().items():
        setattr(settings, key, value)

    agency = db.get(Agency, user.agency_id)
    agency.name = settings.agency_name

    db.commit()
    db.refresh(settings)

    return settings


# ==========================================
# AUTOMATION SETTINGS
# ==========================================

class AutomationSettingsRequest(BaseModel):

    automation_enabled: bool = False

    notification_email: EmailStr | None = None


@router.get("/agency-settings/automation")
def get_automation_settings(

    db: Session = Depends(get_db),

    user: User = Depends(require_admin)

):

    settings = get_or_create_settings(
        db,
        user.agency_id
    )

    return {

        "automation_enabled": settings.automation_enabled,

        "notification_email": settings.notification_email

    }


@router.put("/agency-settings/automation")
def update_automation_settings(

    data: AutomationSettingsRequest,

    db: Session = Depends(get_db),

    user: User = Depends(require_admin)

):

    settings = get_or_create_settings(
        db,
        user.agency_id
    )

    settings.automation_enabled = data.automation_enabled

    settings.notification_email = (

        str(data.notification_email)

        if data.notification_email else ""

    )

    db.commit()

    db.refresh(settings)

    return {

        "success": True,

        "automation_enabled": settings.automation_enabled,

        "notification_email": settings.notification_email

    }

