
import os
import re
import jwt
from fastapi import Request
from rate_limiter import limiter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from dotenv import load_dotenv
from pwdlib import PasswordHash

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import (
    OAuth2PasswordBearer,
    OAuth2PasswordRequestForm
)

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import SessionLocal
from models import User, Agency, AgencySettings


load_dotenv(Path(__file__).with_name(".env"))

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480")
)

if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError("JWT secret key is missing or too short")


router = APIRouter(tags=["Authentication"])

password_hash = PasswordHash.recommended()

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)


# ==========================================
# DATABASE
# ==========================================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==========================================
# PASSWORD SECURITY
# ==========================================

def hash_password(password):
    return password_hash.hash(password)


def verify_password(password, hashed_password):
    return password_hash.verify(
        password,
        hashed_password
    )


# ==========================================
# REGISTRATION SCHEMA
# ==========================================

class RegisterRequest(BaseModel):

    agency_name: str = Field(
        min_length=2,
        max_length=150
    )

    full_name: str = Field(
        min_length=2,
        max_length=150
    )

    email: str = Field(
        min_length=5,
        max_length=150
    )

    password: str = Field(
        min_length=12,
        max_length=128
    )


# ==========================================
# AGENCY SLUG
# ==========================================

def generate_slug(name, db):

    base = re.sub(
        r"[^a-z0-9]+",
        "-",
        name.lower()
    ).strip("-")[:120].rstrip("-")

    if not base:
        base = "agency"

    slug = base
    counter = 1

    while db.query(Agency).filter(
        Agency.slug == slug
    ).first():

        slug = f"{base}-{counter}"
        counter += 1

    return slug


# ==========================================
# JWT TOKEN
# ==========================================

def create_access_token(user):

    expires = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user.id),
        "agency_id": user.agency_id,
        "exp": expires,
        "iat": datetime.now(timezone.utc)
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# ==========================================
# CURRENT USER
# ==========================================

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):

    error = HTTPException(
        status_code=401,
        detail="Invalid or expired session",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={
                "require": ["sub", "exp", "agency_id"]
            }
        )

        user_id = int(payload["sub"])
        agency_id = int(payload["agency_id"])

    except (
        jwt.InvalidTokenError,
        ValueError,
        KeyError,
        TypeError
    ):
        raise error

    user = db.get(User, user_id)

    if not user or not user.is_active:
        raise error

    if user.agency_id != agency_id:
        raise error

    agency = db.get(Agency, user.agency_id)

    if not agency or not agency.is_active:
        raise HTTPException(
            status_code=403,
            detail="Agency account is disabled"
        )

    return user


# ==========================================
# ADMIN PERMISSION
# ==========================================

def require_admin(
    user: User = Depends(get_current_user)
):

    if user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator access required"
        )

    return user


# ==========================================
# USER RESPONSE
# ==========================================

def user_response(user, agency):

    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "agency_id": agency.id,
        "agency_name": agency.name,
        "agency_slug": agency.slug,
        "is_active": user.is_active
    }


# ==========================================
# AGENCY REGISTRATION
# ==========================================

@router.post("/auth/register", status_code=201)
@limiter.limit("3/minute")
def register(
    request: Request,
    data: RegisterRequest,
    db: Session = Depends(get_db)
):

    email = data.email.strip().lower()
    agency_name = data.agency_name.strip()
    full_name = data.full_name.strip()

    if len(agency_name) < 2 or len(full_name) < 2:
        raise HTTPException(
            status_code=400,
            detail="Invalid agency or full name"
        )

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid email address"
        )

    existing = db.query(User).filter(
        User.email == email
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    try:

        agency = Agency(
            name=agency_name,
            slug=generate_slug(agency_name, db),
            is_active=True
        )

        db.add(agency)
        db.flush()

        user = User(
            agency_id=agency.id,
            full_name=full_name,
            email=email,
            hashed_password=hash_password(
                data.password
            ),
            role="admin",
            is_active=True
        )

        db.add(user)

        settings = AgencySettings(
            agency_id=agency.id,
            agency_name=agency.name,
            email=email,
            notification_email="",
            automation_enabled=False
        )

        db.add(settings)

        db.commit()

        db.refresh(user)
        db.refresh(agency)

        return {
            "success": True,
            "message": "Agency registered successfully",
            "access_token": create_access_token(user),
            "token_type": "bearer",
            "user": user_response(user, agency)
        }

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Registration conflict. Please retry."
        )

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to register agency"
        )


# ==========================================
# LOGIN
# ==========================================

@router.post("/auth/login")
@limiter.limit("5/minute")
def login(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):

    email = form.username.strip().lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if not user or not verify_password(
        form.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Account is disabled"
        )

    agency = db.get(Agency, user.agency_id)

    if not agency or not agency.is_active:
        raise HTTPException(
            status_code=403,
            detail="Agency account is disabled"
        )

    return {
        "access_token": create_access_token(user),
        "token_type": "bearer",
        "user": user_response(user, agency)
    }


# ==========================================
# CURRENT PROFILE
# ==========================================

@router.get("/auth/me")
def current_user(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    agency = db.get(Agency, user.agency_id)

    return user_response(user, agency)
