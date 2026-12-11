import os

from urllib.parse import urlencode, urlsplit

from email_service import send_email

from verification_email import (
    build_verification_email
)

from verification_service import (
    hash_token,
    normalize_email,
    ACCOUNT_VERIFICATION,
    NOTIFICATION_VERIFICATION
)


# ==========================================
# TRUSTED VERIFICATION URL
# ==========================================

def build_verification_url(raw_token):

    if not raw_token or len(raw_token) > 256:
        raise ValueError("Invalid verification token")

    frontend_url = os.getenv(
        "VERIFICATION_FRONTEND_URL",
        "https://traveliq-ten.vercel.app"
    ).strip().rstrip("/")

    parsed = urlsplit(frontend_url)

    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path
    ):
        raise ValueError(
            "Invalid verification frontend URL"
        )

    query = urlencode({
        "token": raw_token
    })

    return f"{frontend_url}/verify-email?{query}"


# ==========================================
# SEND VERIFICATION EMAIL
# ==========================================

def send_verification_email(
    recipient,
    full_name,
    raw_token,
    purpose
):

    recipient = normalize_email(recipient or "")

    if not recipient:
        raise ValueError("Recipient is required")

    if purpose not in (
        ACCOUNT_VERIFICATION,
        NOTIFICATION_VERIFICATION
    ):
        raise ValueError(
            "Invalid verification purpose"
        )

    verification_url = build_verification_url(
        raw_token
    )

    email = build_verification_email(
        full_name=(
            full_name
            if purpose == ACCOUNT_VERIFICATION
            else "there"
        ),
        verification_url=verification_url,
        purpose=purpose
    )

    # Prevent duplicate delivery of the same token.
    # Never expose the raw token in the event key.

    event_key = (
        f"traveliq-verification-"
        f"{purpose}-"
        f"{hash_token(raw_token)}"
    )

    return send_email(
        recipient=recipient,
        subject=email["subject"],
        html=email["html"],
        text=email["text"],
        event_key=event_key
    )