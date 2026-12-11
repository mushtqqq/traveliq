
from datetime import datetime, timezone, timedelta

from database import SessionLocal

from models import (
    AutomationEvent,
    Enquiry,
    Agency,
    AgencySettings
)

from email_service import (
    email_enabled,
    send_acknowledgement,
    send_followup_reminder
)


MAX_ATTEMPTS = 4

RETRY_DELAYS = {
    1: 5,
    2: 15,
    3: 60
}


def is_retryable(error):

    status = getattr(error, "status_code", None)

    return (
        isinstance(
            error,
            (TimeoutError, ConnectionError)
        )
        or status in (
            408, 429, 500, 502, 503, 504
        )
    )


def normalize_email(value):

    return (value or "").strip().lower()


def process_automation(
    event_id=None,
    agency_id=None
):

    results = {
        "sent": 0,
        "failed": 0,
        "skipped": 0,
        "retried": 0
    }

    if not email_enabled():

        print("Email automation is disabled.")

        return results

    db = SessionLocal()

    try:

        now = datetime.now(timezone.utc)

        query = db.query(AutomationEvent).filter(

            AutomationEvent.status == "Pending",

            AutomationEvent.scheduled_at <= now

        )

        if event_id is not None:

            query = query.filter(
                AutomationEvent.id == event_id
            )

        if agency_id is not None:

            query = query.filter(
                AutomationEvent.agency_id == agency_id
            )

        events = query.order_by(
            AutomationEvent.id
        ).limit(20).with_for_update(
            skip_locked=True
        ).all()

        for event in events:

            def skip_event(reason):

                event.status = "Skipped"

                event.error_message = reason

                results["skipped"] += 1

            # Validate active agency

            agency = db.query(Agency).filter(

                Agency.id == event.agency_id,

                Agency.is_active.is_(True)

            ).first()

            if not agency:

                skip_event("Agency unavailable")

                continue

            # Validate agency settings

            settings = db.query(AgencySettings).filter(

                AgencySettings.agency_id == event.agency_id

            ).first()

            if not settings or not settings.automation_enabled:

                skip_event("Agency automation disabled")

                continue

            # Validate enquiry ownership

            enquiry = db.query(Enquiry).filter(

                Enquiry.id == event.enquiry_id,

                Enquiry.agency_id == event.agency_id

            ).first()

            if not enquiry:

                skip_event("Enquiry ownership validation failed")

                continue

            if event.event_type == "Acknowledgement":

                expected_recipient = enquiry.email

            elif event.event_type == "Follow-up":

                if enquiry.status in [
                    "Confirmed",
                    "Cancelled"
                ]:

                    skip_event("Enquiry already closed")

                    continue

                expected_recipient = settings.notification_email

            else:

                skip_event("Unknown automation event")

                continue

            # Validate recipient

            if (
                not normalize_email(expected_recipient)

                or normalize_email(event.recipient)
                != normalize_email(expected_recipient)
            ):

                skip_event("Recipient validation failed")

                continue

            if (event.attempts or 0) >= MAX_ATTEMPTS:

                event.status = "Failed"

                event.error_message = "Retry limit reached"

                results["failed"] += 1

                continue

            event.attempts = (
                event.attempts or 0
            ) + 1

            try:

                if event.event_type == "Acknowledgement":

                    result = send_acknowledgement(
                        enquiry,
                        settings,
                        event
                    )

                else:

                    result = send_followup_reminder(
                        enquiry,
                        settings,
                        event
                    )

                if not result.get("success"):

                    raise RuntimeError(
                        "Email was not accepted"
                    )

                event.status = "Sent"

                event.sent_at = datetime.now(
                    timezone.utc
                )

                event.provider_message_id = result.get(
                    "message_id"
                )

                event.error_message = ""

                results["sent"] += 1

            except Exception as error:

                event.error_message = type(error).__name__

                if (
                    is_retryable(error)

                    and event.attempts < MAX_ATTEMPTS
                ):

                    delay = RETRY_DELAYS.get(
                        event.attempts,
                        60
                    )

                    event.status = "Pending"

                    event.scheduled_at = (

                        datetime.now(timezone.utc)

                        + timedelta(minutes=delay)

                    )

                    results["retried"] += 1

                else:

                    event.status = "Failed"

                    results["failed"] += 1

        db.commit()

        print("Automation results:", results)

        return results

    except Exception:

        db.rollback()

        raise

    finally:

        db.close()


if __name__ == "__main__":

    process_automation()
