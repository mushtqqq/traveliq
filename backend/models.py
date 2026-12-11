
from sqlalchemy import (
    Column, Integer, String, Float, DateTime,
    Boolean, Text, ForeignKey, UniqueConstraint
)
from datetime import datetime, timezone, timedelta
from database import Base


def utc_now():
    return datetime.now(timezone.utc)


# ==========================================
# AGENCY
# ==========================================

class Agency(Base):
    __tablename__ = "agencies"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(150), nullable=False)

    slug = Column(
        String(150),
        unique=True,
        nullable=False,
        index=True
    )

    is_active = Column(Boolean, default=True)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )


# ==========================================
# USERS
# ==========================================

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    agency_id = Column(
        Integer,
        ForeignKey("agencies.id"),
        nullable=False,
        index=True
    )

    full_name = Column(String, nullable=False)

    email = Column(
        String,
        unique=True,
        index=True,
        nullable=False
    )

    hashed_password = Column(String, nullable=False)

    role = Column(String, default="staff")

    is_active = Column(Boolean, default=True)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )


# ==========================================
# CUSTOMER ENQUIRIES
# ==========================================

class Enquiry(Base):
    __tablename__ = "enquiries"

    id = Column(Integer, primary_key=True, index=True)

    agency_id = Column(
        Integer,
        ForeignKey("agencies.id"),
        nullable=False,
        index=True
    )

    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    destination = Column(String, nullable=False)

    travellers = Column(Integer, default=1)
    budget = Column(Float, default=0)
    travel_date = Column(String)

    status = Column(String, default="New Lead")

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    follow_up_at = Column(
        DateTime(timezone=True),
        default=lambda: utc_now() + timedelta(hours=24)
    )


# ==========================================
# TRAVEL PACKAGES
# ==========================================

class TravelPackage(Base):
    __tablename__ = "travel_packages"

    id = Column(Integer, primary_key=True, index=True)

    agency_id = Column(
        Integer,
        ForeignKey("agencies.id"),
        nullable=False,
        index=True
    )

    enquiry_id = Column(
        Integer,
        ForeignKey("enquiries.id"),
        nullable=True
    )

    agency_name = Column(String, default="TravelIQ")

    customer_name = Column(String, nullable=False)
    destination = Column(String, nullable=False)

    days = Column(Integer, default=1)
    travellers = Column(Integer, default=1)

    budget = Column(Float, default=0)
    base_cost = Column(Float, default=0)
    markup = Column(Float, default=0)
    selling_price = Column(Float, default=0)
    estimated_profit = Column(Float, default=0)

    travel_style = Column(String, default="Leisure")
    preferences = Column(Text, default="")
    itinerary = Column(Text, nullable=False)
    terms = Column(Text, default="")

    status = Column(String, default="Draft")

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )


# ==========================================
# AGENCY SETTINGS
# ==========================================

class AgencySettings(Base):
    __tablename__ = "agency_settings"

    id = Column(Integer, primary_key=True, index=True)

    agency_id = Column(
        Integer,
        ForeignKey("agencies.id"),
        unique=True,
        nullable=False,
        index=True
    )

    agency_name = Column(String, default="TravelIQ")

    tagline = Column(
        String,
        default="Your Travel Partner"
    )

    email = Column(String, default="")
    phone = Column(String, default="")
    website = Column(String, default="")
    address = Column(Text, default="")

    notification_email = Column(String, default="")

    automation_enabled = Column(
        Boolean,
        default=False,
        nullable=False
    )

    logo_url = Column(Text, default="")
    brand_color = Column(String, default="#0d9488")

    default_markup = Column(Float, default=10.0)

    default_terms = Column(
        Text,
        default="Prices are subject to availability."
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )


# ==========================================
# AUTOMATION EVENTS
# ==========================================

class AutomationEvent(Base):
    __tablename__ = "automation_events"

    __table_args__ = (
        UniqueConstraint(
            "enquiry_id",
            "event_type",
            name="uq_enquiry_event"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    agency_id = Column(
        Integer,
        ForeignKey("agencies.id"),
        nullable=False,
        index=True
    )

    enquiry_id = Column(
        Integer,
        ForeignKey("enquiries.id"),
        nullable=False,
        index=True
    )

    event_type = Column(String, nullable=False)
    recipient = Column(String, nullable=False)
    subject = Column(String, default="")

    status = Column(
        String,
        default="Pending",
        nullable=False,
        index=True
    )

    attempts = Column(Integer, default=0)

    error_message = Column(Text, default="")

    provider_message_id = Column(
        String,
        nullable=True
    )

    scheduled_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        index=True
    )

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    sent_at = Column(
        DateTime(timezone=True),
        nullable=True
    )
