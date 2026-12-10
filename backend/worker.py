
from datetime import datetime, timezone, timedelta

from database import SessionLocal
from models import AutomationEvent, Enquiry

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
        isinstance(error, (TimeoutError, ConnectionError))
        or status in (408, 429, 500, 502, 503, 504)
    )


def process_automation(event_id=None):

    if not email_enabled():
        print("Email automation is disabled.")
        return

    db = SessionLocal()

    results = {
        "sent": 0,
        "failed": 0,
        "skipped": 0,
        "retried": 0
    }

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

        events = query.order_by(
            AutomationEvent.id
        ).limit(20).with_for_update(
            skip_locked=True
        ).all()

        for event in events:

            enquiry = db.get(
                Enquiry, event.enquiry_id
            )

            if not enquiry:
                event.status = "Skipped"
                event.error_message = "Enquiry not found"
                results["skipped"] += 1
                continue

            if event.event_type == "Follow-up":
                if enquiry.status in [
                    "Confirmed", "Cancelled"
                ]:
                    event.status = "Skipped"
                    event.error_message = (
                        "Enquiry already closed"
                    )
                    results["skipped"] += 1
                    continue

            event.attempts = (
                event.attempts or 0
            ) + 1

            try:
                if event.event_type == "Acknowledgement":
                    result = send_acknowledgement(
                        enquiry
                    )

                elif event.event_type == "Follow-up":
                    result = send_followup_reminder(
                        enquiry
                    )

                else:
                    raise ValueError(
                        "Unknown automation event"
                    )

                if result.get("success"):
                    event.status = "Sent"

                    event.sent_at = datetime.now(
                        timezone.utc
                    )

                    event.provider_message_id = (
                        result.get("message_id")
                    )

                    event.error_message = ""
                    results["sent"] += 1

                else:
                    raise RuntimeError(
                        "Email was not accepted"
                    )

            except Exception as error:

                event.error_message = type(error).__name__

                if (
                    is_retryable(error)
                    and event.attempts < MAX_ATTEMPTS
                ):
                    delay = RETRY_DELAYS.get(
                        event.attempts, 60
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

