
import os
import re
import resend

from pathlib import Path
from dotenv import load_dotenv
from html import escape

load_dotenv(Path(__file__).with_name(".env"))

resend.api_key = os.getenv("RESEND_API_KEY")

EMAIL_FROM = os.getenv(
    "EMAIL_FROM",
    "TravelIQ <onboarding@resend.dev>"
)

DASHBOARD_URL = os.getenv(
    "DASHBOARD_URL",
    "https://traveliq-ten.vercel.app"
)


def email_enabled():

    return os.getenv(
        "EMAIL_ENABLED", "false"
    ).lower() == "true"


def send_email(
    recipient,
    subject,
    html,
    event_key,
    text=None
):

    if not email_enabled():

        return {
            "success": False,
            "status": "Disabled"
        }

    if not resend.api_key:

        raise RuntimeError(
            "Email API key is missing"
        )

    if not recipient:

        raise ValueError(
            "Email recipient is missing"
        )

    demo_mode = os.getenv(
        "EMAIL_DEMO_MODE", "true"
    ).lower() != "false"

    demo_recipient = os.getenv(
        "AGENCY_NOTIFICATION_EMAIL", ""
    ).strip().lower()

    if demo_mode:

        if (
            not demo_recipient
            or recipient.strip().lower() != demo_recipient
        ):

            raise ValueError(
                "Recipient is not allowed in demo mode"
            )

    params = {
        "from": EMAIL_FROM,
        "to": [recipient],
        "subject": subject,
        "html": html
    }
    if text:
        params["text"] = text

    response = resend.Emails.send(
        params,
        {"idempotency_key": event_key}
    )

    return {
        "success": True,
        "status": "Sent",
        "message_id": response["id"]
    }


# ==========================================
# AGENCY EMAIL TEMPLATE
# ==========================================

def email_template(title, content, settings):

    agency_name = escape(
        settings.agency_name or "TravelIQ"
    )

    tagline = escape(
        settings.tagline or "Your Travel Partner"
    )

    brand_color = settings.brand_color or "#0d9488"

    if not re.fullmatch(
        r"#[0-9a-fA-F]{6}", brand_color
    ):
        brand_color = "#0d9488"

    return f"""
    <div style="background:#f1f5f9;padding:30px;
                font-family:Arial,sans-serif;">

        <div style="max-width:600px;margin:auto;
                    background:white;border-radius:12px;
                    overflow:hidden;">

            <div style="background:{brand_color};
                        color:white;padding:25px;">

                <h1 style="margin:0;">
                    {agency_name}
                </h1>

                <p>{tagline}</p>

            </div>

            <div style="padding:30px;color:#334155;">

                <h2 style="color:{brand_color};">
                    {escape(title)}
                </h2>

                {content}

            </div>

            <div style="background:#f8fafc;
                        padding:20px;text-align:center;
                        color:#64748b;font-size:12px;">

                Powered by TravelIQ
                <br>
                Travel Business Automation Platform

            </div>

        </div>

    </div>
    """


# ==========================================
# CUSTOMER ACKNOWLEDGEMENT
# ==========================================

def send_acknowledgement(
    enquiry,
    settings,
    event
):

    name = escape(enquiry.name)

    destination = escape(
        enquiry.destination
    )

    agency_name = escape(
        settings.agency_name or "TravelIQ"
    )

    content = f"""

    <p>Hi {name},</p>

    <p>
        Thank you for choosing {agency_name}!
        We have received your travel enquiry.
    </p>

    <div style="background:#f0fdfa;
                padding:20px;border-radius:8px;">

        <p><b>Reference:</b> TIQ-{enquiry.id}</p>

        <p><b>Destination:</b> {destination}</p>

        <p><b>Travellers:</b> {enquiry.travellers}</p>

        <p><b>Budget:</b> INR {enquiry.budget:,.2f}</p>

        <p><b>Travel date:</b>
        {escape(str(enquiry.travel_date or "Flexible"))}</p>

    </div>

    <p>
        Our travel team will review your requirements
        and contact you with a personalized package.
    </p>

    <p>Regards,<br><b>{agency_name} Team</b></p>

    """

    return send_email(

        recipient=event.recipient,

        subject="Your travel enquiry has been received",

        html=email_template(
            "Enquiry Received",
            content,
            settings
        ),

        event_key=(
            f"traveliq-agency-{event.agency_id}"
            f"-event-{event.id}"
        )
    )


# ==========================================
# INTERNAL FOLLOW-UP REMINDER
# ==========================================

def send_followup_reminder(
    enquiry,
    settings,
    event
):

    content = f"""

    <p>Hello Team,</p>

    <p>A customer enquiry requires your attention.</p>

    <div style="background:#fff7ed;
                padding:20px;border-radius:8px;">

        <p><b>Customer:</b> {escape(enquiry.name)}</p>

        <p><b>Email:</b> {escape(enquiry.email)}</p>

        <p><b>Phone:</b> {escape(enquiry.phone or "")}</p>

        <p><b>Destination:</b>
        {escape(enquiry.destination)}</p>

        <p><b>Budget:</b> INR {enquiry.budget:,.2f}</p>

        <p><b>Status:</b> {escape(enquiry.status)}</p>

    </div>

    <p>
        Please contact the customer and update
        their enquiry status.
    </p>

    <a href="{escape(DASHBOARD_URL, quote=True)}"
       style="display:inline-block;background:#0d9488;
              color:white;padding:12px 24px;
              border-radius:6px;text-decoration:none;">

        Open TravelIQ Dashboard

    </a>

    """

    return send_email(

        recipient=event.recipient,

        subject=f"Follow-up required - Enquiry {enquiry.id}",

        html=email_template(
            "Customer Follow-up Reminder",
            content,
            settings
        ),

        event_key=(
            f"traveliq-agency-{event.agency_id}"
            f"-event-{event.id}"
        )
    )
