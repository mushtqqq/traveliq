from datetime import datetime, timezone, timedelta

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request
)

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from auth import get_current_user, require_admin
from database import get_db
from rate_limiter import limiter

from models import (
    User,
    AgencySettings,
    EmailVerificationToken
)

from verification_service import (
    create_verification_token,
    verify_email_token,
    normalize_email,
    ACCOUNT_VERIFICATION,
    NOTIFICATION_VERIFICATION
)

from verification_delivery import send_verification_email
from email_service import email_enabled


router = APIRouter(
    prefix="/verification",
    tags=["Email Verification"]
)

RESEND_COOLDOWN_SECONDS = 60


# ==========================================
# REQUEST SCHEMA
# ==========================================

class VerificationConfirmRequest(BaseModel):

    token: str = Field(
        min_length=1,
        max_length=256
    )


# ==========================================
# RESEND COOLDOWN
# ==========================================

def check_resend_cooldown(
    db,
    user,
    purpose
):

    query = db.query(
        EmailVerificationToken
    ).filter(
        EmailVerificationToken.agency_id == user.agency_id,
        EmailVerificationToken.purpose == purpose
    )

    if purpose == ACCOUNT_VERIFICATION:

        query = query.filter(
            EmailVerificationToken.user_id == user.id
        )

    latest = query.order_by(
        EmailVerificationToken.expires_at.desc()
    ).first()

    if not latest:
        return

    from verification_service import TOKEN_EXPIRY_MINUTES

    created_at = latest.expires_at - timedelta(
        minutes=TOKEN_EXPIRY_MINUTES
    )

    if created_at.tzinfo is None:

        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    elapsed = (
        datetime.now(timezone.utc) - created_at
    ).total_seconds()

    if elapsed < RESEND_COOLDOWN_SECONDS:

        remaining = max(
            1,
            int(RESEND_COOLDOWN_SECONDS - elapsed) + 1
        )

        raise HTTPException(
            status_code=429,
            detail="Please wait before requesting another verification email.",
            headers={
                "Retry-After": str(remaining)
            }
        )


# ==========================================
# GENERATE AND SEND VERIFICATION
# ==========================================

def request_verification(
    db,
    user,
    purpose
):

    if not email_enabled():

        raise HTTPException(
            status_code=503,
            detail="Email verification is temporarily unavailable."
        )

    try:

        locked_user = db.query(User).filter(
            User.id == user.id,
            User.agency_id == user.agency_id,
            User.is_active == True
        ).with_for_update().first()

        if not locked_user:

            raise HTTPException(
                status_code=401,
                detail="Invalid account"
            )

        if purpose == ACCOUNT_VERIFICATION:

            recipient = normalize_email(
                locked_user.email
            )

            if locked_user.email_verified:

                raise HTTPException(
                    status_code=409,
                    detail="Account email is already verified."
                )

        elif purpose == NOTIFICATION_VERIFICATION:

            if locked_user.role != "admin":

                raise HTTPException(
                    status_code=403,
                    detail="Administrator access required."
                )

            settings = db.query(
                AgencySettings
            ).filter(
                AgencySettings.agency_id == locked_user.agency_id
            ).with_for_update().first()

            if not settings:

                raise HTTPException(
                    status_code=404,
                    detail="Agency settings not found."
                )

            recipient = normalize_email(
                settings.notification_email or ""
            )

            if not recipient:

                raise HTTPException(
                    status_code=400,
                    detail="Configure a notification email first."
                )

            if settings.notification_email_verified:

                raise HTTPException(
                    status_code=409,
                    detail="Notification email is already verified."
                )

        else:

            raise HTTPException(
                status_code=400,
                detail="Invalid verification purpose."
            )

        check_resend_cooldown(
            db,
            locked_user,
            purpose
        )

        raw_token = create_verification_token(
            db=db,
            user=locked_user,
            email=recipient,
            purpose=purpose
        )

        result = send_verification_email(
            recipient=recipient,
            full_name=locked_user.full_name,
            raw_token=raw_token,
            purpose=purpose
        )

        if not result.get("success"):

            raise HTTPException(
                status_code=503,
                detail="Unable to send verification email."
            )

        db.commit()

        return {
            "success": True,
            "message": "Verification email sent successfully.",
            "purpose": purpose,
            "resend_after_seconds": RESEND_COOLDOWN_SECONDS
        }

    except HTTPException:

        db.rollback()
        raise

    except ValueError:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Unable to request email verification."
        )

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=502,
            detail="Verification email service is temporarily unavailable."
        )


# ==========================================
# REQUEST ACCOUNT VERIFICATION
# ==========================================

@router.post("/account/request")
@limiter.limit("3/minute")
def request_account_verification(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return request_verification(
        db,
        user,
        ACCOUNT_VERIFICATION
    )


# ==========================================
# REQUEST NOTIFICATION VERIFICATION
# ==========================================

@router.post("/notification/request")
@limiter.limit("3/minute")
def request_notification_verification(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin)
):

    return request_verification(
        db,
        user,
        NOTIFICATION_VERIFICATION
    )


# ==========================================
# CONFIRM EMAIL VERIFICATION
# ==========================================

@router.post("/confirm")
@limiter.limit("10/minute")
def confirm_verification(
    request: Request,
    data: VerificationConfirmRequest,
    db: Session = Depends(get_db)
):

    try:

        result = verify_email_token(
            db,
            data.token
        )

        db.commit()

        return result

    except ValueError:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Verification link is invalid, expired or already used."
        )

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to complete verification."
        )


# ==========================================
# VERIFICATION STATUS
# ==========================================

@router.get("/status")
@limiter.limit("30/minute")
def verification_status(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    result = {
        "account": {
            "email": user.email,
            "verified": bool(user.email_verified),
            "verified_at": user.email_verified_at
        },
        "notification": None
    }

    if user.role == "admin":

        settings = db.query(
            AgencySettings
        ).filter(
            AgencySettings.agency_id == user.agency_id
        ).first()

        if settings:

            result["notification"] = {
                "email": settings.notification_email,
                "verified": bool(
                    settings.notification_email_verified
                ),
                "verified_at": (
                    settings.notification_email_verified_at
                )
            }

    return result