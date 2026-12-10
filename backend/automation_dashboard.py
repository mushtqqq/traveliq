
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from database import get_db
from models import AutomationEvent, Enquiry
from auth import get_current_user


router = APIRouter(
    prefix="/automation",
    tags=["Automation Dashboard"],
    dependencies=[Depends(get_current_user)]
)


@router.get("/summary")
def automation_summary(
    db: Session = Depends(get_db)
):
    rows = (
        db.query(
            AutomationEvent.status,
            func.count(AutomationEvent.id)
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


@router.get("/events")
def get_automation_events(
    status: str | None = None,
    event_type: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):

    query = (
        db.query(AutomationEvent, Enquiry)
        .outerjoin(
            Enquiry,
            AutomationEvent.enquiry_id == Enquiry.id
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
        .order_by(AutomationEvent.id.desc())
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
