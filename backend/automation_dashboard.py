
from fastapi import (
    APIRouter,
    Depends,
    Query,
    HTTPException
)

from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from datetime import datetime, timezone

from database import get_db

from models import (
    AutomationEvent,
    Enquiry,
    AgencySettings,
    User
)

from auth import (
    get_current_user,
    require_admin
)


router = APIRouter(
    prefix="/automation",
    tags=["Automation Dashboard"]
)


# ==========================================
# AGENCY AUTOMATION SUMMARY
# ==========================================

@router.get("/summary")
def automation_summary(

    db: Session = Depends(get_db),

    user: User = Depends(get_current_user)

):

    rows = (

        db.query(
            AutomationEvent.status,
            func.count(AutomationEvent.id)
        )

        .filter(
            AutomationEvent.agency_id == user.agency_id
        )

        .group_by(AutomationEvent.status)

        .all()

    )

    counts = dict(rows)

    return {

        "total": sum(counts.values()),

        "sent": counts.get("Sent", 0),

        "pending": counts.get("Pending", 0),

        "failed": counts.get("Failed", 0),

        "skipped": counts.get("Skipped", 0)

    }


# ==========================================
# AGENCY AUTOMATION EVENTS
# ==========================================

@router.get("/events")
def get_automation_events(

    status: str | None = None,

    event_type: str | None = None,

    limit: int = Query(
        default=50,
        ge=1,
        le=100
    ),

    offset: int = Query(
        default=0,
        ge=0
    ),

    db: Session = Depends(get_db),

    user: User = Depends(get_current_user)

):

    query = (

        db.query(
            AutomationEvent,
            Enquiry
        )

        .outerjoin(

            Enquiry,

            and_(

                AutomationEvent.enquiry_id == Enquiry.id,

                AutomationEvent.agency_id == Enquiry.agency_id

            )

        )

        .filter(
            AutomationEvent.agency_id == user.agency_id
        )

    )

    if status and status != "All":

        query = query.filter(
            AutomationEvent.status == status
        )

    if event_type and event_type != "All":

        query = query.filter(
            AutomationEvent.event_type == event_type
        )

    total = query.count()

    rows = (

        query

        .order_by(
            AutomationEvent.id.desc()
        )

        .offset(offset)

        .limit(limit)

        .all()

    )

    events = []

    for event, enquiry in rows:

        events.append({

            "id": event.id,

            "enquiry_id": event.enquiry_id,

            "customer_name": (
                enquiry.name if enquiry else "Unknown"
            ),

            "destination": (
                enquiry.destination if enquiry else ""
            ),

            "event_type": event.event_type,

            "recipient": event.recipient,

            "subject": event.subject,

            "status": event.status,

            "attempts": event.attempts,

            "error_message": event.error_message,

            "scheduled_at": event.scheduled_at,

            "created_at": event.created_at,

            "sent_at": event.sent_at

        })

    return {

        "total": total,

        "limit": limit,

        "offset": offset,

        "events": events

    }


# ==========================================
# MANUAL RETRY - ADMIN ONLY
# ==========================================

@router.post("/events/{event_id}/retry")
def retry_event(

    event_id: int,

    db: Session = Depends(get_db),

    user: User = Depends(require_admin)

):

    event = db.query(AutomationEvent).filter(

        AutomationEvent.id == event_id,

        AutomationEvent.agency_id == user.agency_id

    ).with_for_update().first()

    if not event:

        raise HTTPException(
            status_code=404,
            detail="Automation event not found"
        )

    if event.status != "Failed":

        raise HTTPException(
            status_code=400,
            detail="Only failed events can be retried"
        )

    if event.provider_message_id:

        raise HTTPException(
            status_code=409,
            detail="Event already accepted by email provider"
        )

    settings = db.query(AgencySettings).filter(

        AgencySettings.agency_id == user.agency_id

    ).first()

    if not settings or not settings.automation_enabled:

        raise HTTPException(
            status_code=400,
            detail="Agency automation is disabled"
        )

    event.status = "Pending"

    event.attempts = 0

    event.error_message = ""

    event.scheduled_at = datetime.now(
        timezone.utc
    )

    db.commit()

    return {

        "success": True,

        "message": "Automation event queued for retry"

    }
