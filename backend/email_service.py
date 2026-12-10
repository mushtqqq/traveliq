
import os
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

AGENCY_EMAIL = os.getenv(
    "AGENCY_NOTIFICATION_EMAIL", ""
)

DASHBOARD_URL = os.getenv(
    "DASHBOARD_URL",
    "https://traveliq-ten.vercel.app"
)


def email_enabled():
    return os.getenv(
        "EMAIL_ENABLED", "false"
    ).lower() == "true"


def send_email(recipient, subject, html, event_key):

    if not email_enabled():
        return {
            "success": False,
            "status": "Disabled"
        }

    if not resend.api_key:
        raise RuntimeError("Email API key is missing")

    if not recipient:
        raise ValueError("Email recipient is missing")

    # Demo email protection
    demo_mode = os.getenv(
        "EMAIL_DEMO_MODE", "true"
    ).lower() != "false"

    if demo_mode:
        if recipient.strip().lower() != AGENCY_EMAIL.strip().lower():
            raise ValueError(
                "Recipient is not allowed in demo mode."
            )

    params = {
        "from": EMAIL_FROM,
        "to": [recipient],
        "subject": subject,
        "html": html
    }

    response = resend.Emails.send(
        params,
        {"idempotency_key": event_key}
    )

    return {
        "success": True,
        "status": "Sent",
        "message_id": response["id"]
    }


def email_template(title, content):

    return f"""
    <div style="background:#f1f5f9;padding:30px;
                font-family:Arial,sans-serif;">
        <div style="max-width:600px;margin:auto;
                    background:white;border-radius:12px;
                    overflow:hidden;">

            <div style="background:#0f172a;color:white;
                        padding:25px;">
                <h1 style="margin:0;">TravelIQ</h1>
                <p style="color:#5eead4;">
                    Explore. Experience. Discover.
                </p>
            </div>

            <div style="padding:30px;color:#334155;">
                <h2 style="color:#0d9488;">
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


def send_acknowledgement(enquiry):

    name = escape(enquiry.name)
    destination = escape(enquiry.destination)

    subject = "Your travel enquiry has been received"

    content = f"""
    <p>Hi {name},</p>

    <p>Thank you for choosing TravelIQ!
    We have successfully received your travel enquiry.</p>

    <div style="background:#f0fdfa;padding:20px;
                border-radius:8px;">
        <p><b>Enquiry ID:</b> TIQ-{enquiry.id}</p>
        <p><b>Destination:</b> {destination}</p>
        <p><b>Travellers:</b> {enquiry.travellers}</p>
        <p><b>Budget:</b> INR {enquiry.budget:,.2f}</p>
        <p><b>Travel date:</b>
        {escape(enquiry.travel_date or "Flexible")}</p>
    </div>

    <p>Our travel team will review your requirements
    and get back to you with a personalized package.</p>

    <p>Regards,<br><b>TravelIQ Team</b></p>
    """

    return send_email(
        recipient=enquiry.email,
        subject=subject,
        html=email_template(
            "Enquiry Confirmed", content
        ),
        event_key=f"acknowledgement-{enquiry.id}"
    )


def send_followup_reminder(enquiry):

    name = escape(enquiry.name)
    destination = escape(enquiry.destination)

    subject = f"Follow-up required - Enquiry {enquiry.id}"

    content = f"""
    <p>Hello Team,</p>

    <p>The following customer enquiry requires
    your attention.</p>

    <div style="background:#fff7ed;padding:20px;
                border-radius:8px;">
        <p><b>Customer:</b> {name}</p>
        <p><b>Email:</b> {escape(enquiry.email)}</p>
        <p><b>Phone:</b> {escape(enquiry.phone)}</p>
        <p><b>Destination:</b> {destination}</p>
        <p><b>Budget:</b> INR {enquiry.budget:,.2f}</p>
        <p><b>Status:</b> {escape(enquiry.status)}</p>
    </div>

    <p>Please contact the customer and update
    their enquiry status.</p>

    <a href="{escape(DASHBOARD_URL, quote=True)}"
       style="display:inline-block;background:#0d9488;
              color:white;padding:12px 24px;
              border-radius:6px;text-decoration:none;">
        Open TravelIQ Dashboard
    </a>
    """

    return send_email(
        recipient=AGENCY_EMAIL,
        subject=subject,
        html=email_template(
            "Customer Follow-up Reminder", content
        ),
        event_key=f"followup-{enquiry.id}"
    )
