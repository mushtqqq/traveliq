from sqlalchemy import Boolean
from sqlalchemy import Text
from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime, timezone, timedelta
from database import Base


class Enquiry(Base):
    __tablename__ = "enquiries"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    destination = Column(String, nullable=False)
    travellers = Column(Integer, default=1)
    budget = Column(Float, default=0)
    travel_date = Column(String)
    status = Column(String, default="New Lead")

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    follow_up_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
        + timedelta(minutes=1)
    )

class TravelPackage(Base):
    __tablename__ = "travel_packages"

    id = Column(Integer, primary_key=True, index=True)

    enquiry_id = Column(Integer, nullable=True)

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
        DateTime,
        default=datetime.utcnow
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )


class AgencySettings(Base):
    __tablename__ = "agency_settings"

    id = Column(Integer, primary_key=True, index=True)

    agency_name = Column(String, default="TravelIQ")
    tagline = Column(String, default="Your Travel Partner")

    email = Column(String, default="")
    phone = Column(String, default="")
    website = Column(String, default="")
    address = Column(Text, default="")

    logo_url = Column(Text, default="")
    brand_color = Column(String, default="#0d9488")

    default_markup = Column(Float, default=10.0)
    default_terms = Column(
        Text,
        default="Prices are subject to availability."
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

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
        DateTime,
        default=datetime.utcnow
    )

