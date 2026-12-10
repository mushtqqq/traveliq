
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import SessionLocal
from models import AgencySettings

from auth import get_current_user, require_admin

router = APIRouter(
    tags=["Agency Settings"],
    dependencies=[Depends(get_current_user)]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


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


def get_or_create_settings(db):
    settings = db.get(AgencySettings, 1)

    if not settings:
        settings = AgencySettings(id=1)
        db.add(settings)
        db.commit()
        db.refresh(settings)

    return settings


@router.get("/agency-settings")
def get_settings(db: Session = Depends(get_db)):
    return get_or_create_settings(db)


@router.put(
    "/agency-settings",
    dependencies=[Depends(require_admin)]
)
def update_settings(
    data: AgencyRequest,
    db: Session = Depends(get_db)
):
    settings = get_or_create_settings(db)

    for key, value in data.model_dump().items():
        setattr(settings, key, value)

    db.commit()
    db.refresh(settings)

    return settings
