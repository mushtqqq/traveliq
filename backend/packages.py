
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional, Literal

from database import SessionLocal
from models import (
    TravelPackage,
    Enquiry,
    User,
    Agency,
    AgencySettings
)
from quotation import generate_quotation
from auth import get_current_user


router = APIRouter(tags=["Travel Packages"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==========================================
# REQUEST SCHEMAS
# ==========================================

class PackageRequest(BaseModel):

    enquiry_id: Optional[int] = None

    agency_name: str = Field(
        default="TravelIQ",
        min_length=1
    )

    customer_name: str = Field(min_length=1)
    destination: str = Field(min_length=1)

    days: int = Field(ge=1, le=30)
    travellers: int = Field(ge=1, le=100)

    budget: float = Field(default=0, ge=0)

    base_cost: float = Field(
        default=0,
        ge=0,
        le=100000000
    )

    markup: float = Field(
        default=0,
        ge=0,
        le=100
    )

    travel_style: str = "Leisure"
    preferences: str = ""

    itinerary: str = Field(
        min_length=1,
        max_length=60000
    )

    terms: str = Field(
        default="",
        max_length=5000
    )

    status: Literal[
        "Draft",
        "Sent",
        "Accepted",
        "Rejected"
    ] = "Draft"


class PackageStatus(BaseModel):

    status: Literal[
        "Draft",
        "Sent",
        "Accepted",
        "Rejected"
    ]


# ==========================================
# PRICING
# ==========================================

def calculate_pricing(data):

    profit = round(
        data.base_cost * data.markup / 100,
        2
    )

    return {
        "estimated_profit": profit,
        "selling_price": round(
            data.base_cost + profit,
            2
        )
    }


# ==========================================
# AGENCY BRANDING
# ==========================================

def get_agency_name(db, agency_id):

    settings = db.query(AgencySettings).filter(
        AgencySettings.agency_id == agency_id
    ).first()

    if settings and settings.agency_name:
        return settings.agency_name

    agency = db.get(Agency, agency_id)

    if not agency:
        raise HTTPException(
            status_code=404,
            detail="Agency not found"
        )

    return agency.name


# ==========================================
# VALIDATE LINKED ENQUIRY
# ==========================================

def validate_enquiry(db, enquiry_id, agency_id):

    if enquiry_id is None:
        return

    enquiry = db.query(Enquiry).filter(
        Enquiry.id == enquiry_id,
        Enquiry.agency_id == agency_id
    ).first()

    if not enquiry:
        raise HTTPException(
            status_code=404,
            detail="Enquiry not found"
        )


# ==========================================
# FIND AGENCY PACKAGE
# ==========================================

def find_package(package_id, db, agency_id):

    package = db.query(TravelPackage).filter(
        TravelPackage.id == package_id,
        TravelPackage.agency_id == agency_id
    ).first()

    if not package:
        raise HTTPException(
            status_code=404,
            detail="Travel package not found"
        )

    return package


# ==========================================
# CREATE PACKAGE
# ==========================================

@router.post("/packages", status_code=201)
def save_package(
    data: PackageRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    validate_enquiry(
        db,
        data.enquiry_id,
        user.agency_id
    )

    values = data.model_dump(
        exclude={"agency_name"}
    )

    package = TravelPackage(
        agency_id=user.agency_id,
        agency_name=get_agency_name(
            db,
            user.agency_id
        ),
        **values,
        **calculate_pricing(data)
    )

    db.add(package)
    db.commit()
    db.refresh(package)

    return package


# ==========================================
# LIST AGENCY PACKAGES
# ==========================================

@router.get("/packages")
def get_packages(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return db.query(TravelPackage).filter(
        TravelPackage.agency_id == user.agency_id
    ).order_by(
        TravelPackage.id.desc()
    ).all()


# ==========================================
# GET SPECIFIC PACKAGE
# ==========================================

@router.get("/packages/{package_id}")
def get_package(
    package_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return find_package(
        package_id,
        db,
        user.agency_id
    )


# ==========================================
# UPDATE PACKAGE
# ==========================================

@router.put("/packages/{package_id}")
def update_package(
    package_id: int,
    data: PackageRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    package = find_package(
        package_id,
        db,
        user.agency_id
    )

    validate_enquiry(
        db,
        data.enquiry_id,
        user.agency_id
    )

    values = {
        **data.model_dump(
            exclude={"agency_name"}
        ),
        **calculate_pricing(data)
    }

    values["agency_name"] = get_agency_name(
        db,
        user.agency_id
    )

    for key, value in values.items():
        setattr(package, key, value)

    db.commit()
    db.refresh(package)

    return package


# ==========================================
# UPDATE PACKAGE STATUS
# ==========================================

@router.patch("/packages/{package_id}/status")
def update_package_status(
    package_id: int,
    data: PackageStatus,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    package = find_package(
        package_id,
        db,
        user.agency_id
    )

    package.status = data.status

    db.commit()
    db.refresh(package)

    return package


# ==========================================
# DELETE PACKAGE
# ==========================================

@router.delete("/packages/{package_id}")
def delete_package(
    package_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    package = find_package(
        package_id,
        db,
        user.agency_id
    )

    db.delete(package)
    db.commit()

    return {
        "success": True,
        "message": "Travel package deleted"
    }


# ==========================================
# DOWNLOAD QUOTATION PDF
# ==========================================

@router.get("/packages/{package_id}/pdf")
def download_package_pdf(
    package_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    package = find_package(
        package_id,
        db,
        user.agency_id
    )

    if package.base_cost <= 0:
        raise HTTPException(
            status_code=400,
            detail="Enter a verified package cost first"
        )

    pdf = generate_quotation(
        agency_name=get_agency_name(
            db,
            user.agency_id
        ),
        customer_name=package.customer_name,
        destination=package.destination,
        days=package.days,
        travellers=package.travellers,
        base_cost=package.base_cost,
        margin=package.markup,
        itinerary=package.itinerary,
        terms=package.terms
    )

    return StreamingResponse(
        pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition":
            f'attachment; filename="TravelIQ-Package-{package_id}.pdf"'
        }
    )
