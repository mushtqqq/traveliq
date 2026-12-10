
from datetime import datetime, timezone, timedelta

from sqlalchemy.orm import Session
from models import AutomationEvent
from email_service import AGENCY_EMAIL


def queue_enquiry_automation(
    db: Session,
    enquiry
):
    now = datetime.now(timezone.utc)

    acknowledgement = AutomationEvent(
        enquiry_id=enquiry.id,
        event_type="Acknowledgement",
        recipient=enquiry.email,
        subject="Your travel enquiry has been received",
        status="Pending",
        scheduled_at=now
    )

    db.add(acknowledgement)

    if AGENCY_EMAIL:
        followup = AutomationEvent(
            enquiry_id=enquiry.id,
            event_type="Follow-up",
            recipient=AGENCY_EMAIL,
            subject=f"Follow-up required - Enquiry {enquiry.id}",
            status="Pending",
            scheduled_at=now + timedelta(hours=24)
        )

        db.add(followup)
