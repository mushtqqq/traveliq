import os
from fastapi import Request
from rate_limiter import limiter
from models import User
from automation import queue_enquiry_automation
from dotenv import load_dotenv
from fastapi import Depends
from auth import get_current_user, require_admin
from security import require_user_or_automation
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Literal

from database import engine, get_db
from models import Base, Enquiry

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="TravelIQ API",
    description="Travel Business Automation Platform",
    version="1.0.0"
)

load_dotenv()

frontend_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:3000"
)

allowed_origins = [
    origin.strip()
    for origin in frontend_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


class EnquiryCreate(BaseModel):
    name: str = Field(min_length=1)
    email: str = Field(min_length=1)
    phone: str = Field(min_length=1)
    destination: str = Field(min_length=1)
    travellers: int = Field(default=1, ge=1)
    budget: float = Field(default=0, ge=0)
    travel_date: str = ""


class StatusUpdate(BaseModel):
    status: Literal[
        "New Lead",
        "Contacted",
        "Quoted",
        "Confirmed",
        "Cancelled"
    ]


@app.get("/")
def home():
    return {
        "message": "TravelIQ API is running",
        "status": "online"
    }





# ==========================================
# CREATE ENQUIRY
# ==========================================

@app.post("/enquiries", status_code=201)
def create_enquiry(
    enquiry: EnquiryCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    try:
        new_enquiry = Enquiry(
            agency_id=user.agency_id,
            **enquiry.model_dump()
        )

        db.add(new_enquiry)
        db.flush()

        queue_enquiry_automation(
            db,
            new_enquiry
        )

        db.commit()
        db.refresh(new_enquiry)

        return new_enquiry

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to save enquiry."
        )


# ==========================================
# GET AGENCY ENQUIRIES
# ==========================================

@app.get("/enquiries")
def get_enquiries(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return db.query(Enquiry).filter(
        Enquiry.agency_id == user.agency_id
    ).order_by(
        Enquiry.id.desc()
    ).all()


# ==========================================
# UPDATE ENQUIRY STATUS
# ==========================================

@app.patch("/enquiries/{enquiry_id}")
def update_status(
    enquiry_id: int,
    data: StatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    enquiry = db.query(Enquiry).filter(
        Enquiry.id == enquiry_id,
        Enquiry.agency_id == user.agency_id
    ).first()

    if not enquiry:
        raise HTTPException(
            status_code=404,
            detail="Enquiry not found"
        )

    enquiry.status = data.status

    db.commit()
    db.refresh(enquiry)

    return enquiry


# ==========================================
# AGENCY DASHBOARD
# ==========================================

@app.get("/dashboard")
def dashboard(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    enquiries = db.query(Enquiry).filter(
        Enquiry.agency_id == user.agency_id
    ).all()

    total = len(enquiries)

    confirmed = [
        e for e in enquiries
        if e.status == "Confirmed"
    ]

    pending = [
        e for e in enquiries
        if e.status not in [
            "Confirmed",
            "Cancelled"
        ]
    ]

    return {
        "total_enquiries": total,

        "confirmed_bookings": len(confirmed),

        "pending_enquiries": len(pending),

        "potential_booking_value": sum(
            e.budget for e in confirmed
        ),

        "conversion_rate": round(
            len(confirmed) / total * 100, 2
        ) if total else 0
    }





from ai_engine import generate_itinerary
from pydantic import BaseModel, Field
from fastapi import HTTPException


class ItineraryRequest(BaseModel):
    destination: str = Field(min_length=1, max_length=150)
    days: int = Field(ge=1, le=30)
    travellers: int = Field(ge=1, le=100)
    budget: float = Field(gt=0)
    travel_style: str = "Leisure"
    preferences: str = Field(default="", max_length=2000)



@app.post(
    "/generate-itinerary",
    dependencies=[Depends(get_current_user)]
)
@limiter.limit("10/minute")
def create_itinerary(
    request: Request,
    data: ItineraryRequest
):
    try:
        itinerary = generate_itinerary(
            destination=data.destination,
            days=data.days,
            travellers=data.travellers,
            budget=data.budget,
            travel_style=data.travel_style,
            preferences=data.preferences
        )

        return {
            "success": True,
            "destination": data.destination,
            "days": data.days,
            "travellers": data.travellers,
            "budget": data.budget,
            "itinerary": itinerary
        }

    except Exception as e:
        print(type(e).__name__)

        raise HTTPException(
            status_code=502,
            detail="Unable to generate itinerary. Check Gemini configuration and quota."
        )


from quotation import generate_quotation
from fastapi.responses import StreamingResponse


class QuotationRequest(BaseModel):
    agency_name: str = Field(min_length=1, max_length=150)
    customer_name: str = Field(min_length=1, max_length=150)
    destination: str = Field(min_length=1, max_length=150)
    days: int = Field(ge=1, le=30)
    travellers: int = Field(ge=1, le=100)
    base_cost: float = Field(gt=0, le=100000000)
    margin: float = Field(ge=0, le=100)
    itinerary: str = Field(min_length=1, max_length=60000)
    terms: str = Field(default="", max_length=5000)



@app.post("/generate-quotation")
@limiter.limit("20/minute")
def create_quotation(
    request: Request,
    data: QuotationRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    agency_name = get_agency_name(
        db,
        user.agency_id
    )

    try:
        pdf = generate_quotation(
            agency_name=agency_name,
            customer_name=data.customer_name,
            destination=data.destination,
            days=data.days,
            travellers=data.travellers,
            base_cost=data.base_cost,
            margin=data.margin,
            itinerary=data.itinerary,
            terms=data.terms
        )

        return StreamingResponse(
            pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                'attachment; filename="TravelIQ-Quotation.pdf"'
            }
        )

    except Exception as e:
        print(type(e).__name__)

        raise HTTPException(
            status_code=500,
            detail="Unable to generate quotation PDF."
        )

from packages import (
    router as packages_router,
    get_agency_name
)

app.include_router(packages_router)
from agency import router as agency_router

app.include_router(agency_router)

from auth import router as auth_router

app.include_router(auth_router)

from public_enquiry import router as public_router
from rate_limiter import limiter

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

app.include_router(public_router)
from scheduler import router as scheduler_router

app.include_router(scheduler_router)

from automation_dashboard import router as automation_dashboard_router

app.include_router(automation_dashboard_router)

# ==========================================
# EMAIL VERIFICATION API
# ==========================================

from verification_api import router as verification_router

app.include_router(verification_router)
