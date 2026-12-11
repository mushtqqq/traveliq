
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from models import AutomationEvent, AgencySettings


def queue_enquiry_automation(
    db: Session,
    enquiry
):
    settings = db.query(AgencySettings).filter(
        AgencySettings.agency_id == enquiry.agency_id
    ).first()

    if not settings or not settings.automation_enabled:
        return

    now = datetime.now(timezone.utc)

    acknowledgement = AutomationEvent(
        agency_id=enquiry.agency_id,
        enquiry_id=enquiry.id,
        event_type="Acknowledgement",
        recipient=enquiry.email,
        subject="Your travel enquiry has been received",
        status="Pending",
        scheduled_at=now
    )

    db.add(acknowledgement)

    if settings.notification_email:

        followup = AutomationEvent(
            agency_id=enquiry.agency_id,
            enquiry_id=enquiry.id,
            event_type="Follow-up",
            recipient=settings.notification_email,
            subject=f"Follow-up required - Enquiry {enquiry.id}",
            status="Pending",
            scheduled_at=now + timedelta(hours=24)
        )

        db.add(followup)
