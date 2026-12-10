
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional, Literal

from database import SessionLocal
from models import TravelPackage
from quotation import generate_quotation

from auth import get_current_user

router = APIRouter(
    tags=["Travel Packages"],
    dependencies=[Depends(get_current_user)]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class PackageRequest(BaseModel):
    enquiry_id: Optional[int] = None

    agency_name: str = Field(default="TravelIQ", min_length=1)
    customer_name: str = Field(min_length=1)
    destination: str = Field(min_length=1)

    days: int = Field(ge=1, le=30)
    travellers: int = Field(ge=1, le=100)

    budget: float = Field(default=0, ge=0)
    base_cost: float = Field(default=0, ge=0, le=100000000)
    markup: float = Field(default=0, ge=0, le=100)

    travel_style: str = "Leisure"
    preferences: str = ""
    itinerary: str = Field(min_length=1, max_length=60000)
    terms: str = Field(default="", max_length=5000)

    status: Literal[
        "Draft", "Sent", "Accepted", "Rejected"
    ] = "Draft"


class PackageStatus(BaseModel):
    status: Literal[
        "Draft", "Sent", "Accepted", "Rejected"
    ]


def calculate_pricing(data):
    profit = round(
        data.base_cost * data.markup / 100, 2
    )

    return {
        "estimated_profit": profit,
        "selling_price": round(
            data.base_cost + profit, 2
        )
    }


def find_package(package_id, db):
    package = db.query(TravelPackage).filter(
        TravelPackage.id == package_id
    ).first()

    if not package:
        raise HTTPException(
            status_code=404,
            detail="Travel package not found"
        )

    return package


# Save a new travel package

@router.post("/packages", status_code=201)
def save_package(
    data: PackageRequest,
    db: Session = Depends(get_db)
):
    package = TravelPackage(
        **data.model_dump(),
        **calculate_pricing(data)
    )

    db.add(package)
    db.commit()
    db.refresh(package)

    return package


# Retrieve all saved packages

@router.get("/packages")
def get_packages(db: Session = Depends(get_db)):
    return db.query(TravelPackage).order_by(
        TravelPackage.id.desc()
    ).all()


# Retrieve a specific package

@router.get("/packages/{package_id}")
def get_package(
    package_id: int,
    db: Session = Depends(get_db)
):
    return find_package(package_id, db)


# Edit a saved package

@router.put("/packages/{package_id}")
def update_package(
    package_id: int,
    data: PackageRequest,
    db: Session = Depends(get_db)
):
    package = find_package(package_id, db)

    values = {
        **data.model_dump(),
        **calculate_pricing(data)
    }

    for key, value in values.items():
        setattr(package, key, value)

    db.commit()
    db.refresh(package)

    return package


# Update quotation status

@router.patch("/packages/{package_id}/status")
def update_package_status(
    package_id: int,
    data: PackageStatus,
    db: Session = Depends(get_db)
):
    package = find_package(package_id, db)

    package.status = data.status

    db.commit()
    db.refresh(package)

    return package


# Delete a package

@router.delete("/packages/{package_id}")
def delete_package(
    package_id: int,
    db: Session = Depends(get_db)
):
    package = find_package(package_id, db)

    db.delete(package)
    db.commit()

    return {
        "success": True,
        "message": "Travel package deleted"
    }


# Download PDF from a saved package

@router.get("/packages/{package_id}/pdf")
def download_package_pdf(
    package_id: int,
    db: Session = Depends(get_db)
):
    package = find_package(package_id, db)

    if package.base_cost <= 0:
        raise HTTPException(
            status_code=400,
            detail="Enter a verified package cost first"
        )

    pdf = generate_quotation(
        agency_name=package.agency_name,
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
