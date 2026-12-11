from html import escape
from urllib.parse import urlsplit

from verification_service import (
    TOKEN_EXPIRY_MINUTES,
    ACCOUNT_VERIFICATION,
    NOTIFICATION_VERIFICATION
)


# ==========================================
# PROFESSIONAL VERIFICATION EMAIL TEMPLATE
# ==========================================

def build_verification_email(
    full_name,
    verification_url,
    purpose
):

    parsed_url = urlsplit(verification_url)

    if parsed_url.scheme != "https" or not parsed_url.hostname:
        raise ValueError("A secure verification URL is required")

    name = full_name or "there"

    safe_name = escape(name)
    safe_url = escape(verification_url, quote=True)

    if purpose == ACCOUNT_VERIFICATION:

        subject = "Verify your TravelIQ account"

        title = "Verify your email address"

        description = (
            "Welcome to TravelIQ! Please verify your "
            "email address to securely activate "
            "your account."
        )

        button_text = "Verify Email Address"

    elif purpose == NOTIFICATION_VERIFICATION:

        subject = "Verify your agency notification email"

        title = "Confirm your notification email"

        description = (
            "A request was made to use this email "
            "address for your agency's notifications. "
            "Please confirm this address to receive "
            "important business updates."
        )

        button_text = "Confirm Notification Email"

    else:

        raise ValueError("Invalid verification purpose")

    html = f"""
    <!DOCTYPE html>
    <html lang="en">

    <head>
        <meta charset="UTF-8">
        <meta name="viewport"
              content="width=device-width, initial-scale=1.0">
        <title>{title}</title>
    </head>

    <body style="margin:0;padding:0;background:#f1f5f9;
                 font-family:Arial,Helvetica,sans-serif;">

        <table role="presentation" width="100%"
               cellspacing="0" cellpadding="0"
               style="background:#f1f5f9;">

            <tr>
                <td align="center" style="padding:32px 12px;">

                    <table role="presentation"
                           width="100%"
                           cellspacing="0"
                           cellpadding="0"
                           style="max-width:600px;
                                  background:#ffffff;
                                  border-radius:16px;
                                  overflow:hidden;">

                        <!-- BRAND HEADER -->

                        <tr>
                            <td style="background:#0f172a;
                                       padding:32px;">

                                <h1 style="color:#ffffff;
                                           margin:0;
                                           font-size:30px;">
                                    TravelIQ
                                </h1>

                                <p style="color:#94a3b8;
                                          font-size:11px;
                                          letter-spacing:2px;
                                          margin:8px 0 0;">
                                    INTELLIGENT TRAVEL OPERATIONS
                                </p>

                            </td>
                        </tr>

                        <!-- MAIN CONTENT -->

                        <tr>
                            <td style="padding:36px 32px;
                                       color:#334155;">

                                <p style="color:#2563eb;
                                          font-size:12px;
                                          font-weight:bold;
                                          letter-spacing:2px;">
                                    SECURITY VERIFICATION
                                </p>

                                <h2 style="color:#0f172a;
                                           font-size:26px;
                                           margin:16px 0;">
                                    {title}
                                </h2>

                                <p style="font-size:15px;">
                                    Hi {safe_name},
                                </p>

                                <p style="font-size:15px;
                                          line-height:1.8;">
                                    {description}
                                </p>

                                <!-- VERIFICATION BUTTON -->

                                <table role="presentation"
                                       cellspacing="0"
                                       cellpadding="0"
                                       style="margin:28px auto;">

                                    <tr>
                                        <td style="background:#2563eb;
                                                   border-radius:8px;">

                                            <a href="{safe_url}"
                                               style="display:inline-block;
                                                      padding:16px 28px;
                                                      color:#ffffff;
                                                      font-size:15px;
                                                      font-weight:bold;
                                                      text-decoration:none;">

                                                {button_text}

                                            </a>

                                        </td>
                                    </tr>

                                </table>

                                <!-- EXPIRY NOTICE -->

                                <div style="background:#eff6ff;
                                            padding:18px;
                                            border-radius:8px;
                                            border-left:4px solid #2563eb;">

                                    <p style="margin:0;
                                              font-size:14px;
                                              color:#1e40af;
                                              line-height:1.6;">

                                        <strong>Security notice</strong><br>

                                        This verification link expires
                                        in {TOKEN_EXPIRY_MINUTES} minutes
                                        and can only be used once.

                                    </p>

                                </div>

                                <!-- FALLBACK LINK -->

                                <p style="font-size:13px;
                                          color:#64748b;
                                          margin-top:28px;">

                                    If the button does not work,
                                    copy and paste this link into
                                    your browser:

                                </p>

                                <p style="font-size:12px;
                                          word-break:break-all;
                                          overflow-wrap:anywhere;">

                                    <a href="{safe_url}"
                                       style="color:#2563eb;">

                                        {safe_url}

                                    </a>

                                </p>

                                <hr style="border:0;
                                           border-top:1px solid #e2e8f0;
                                           margin:28px 0;">

                                <p style="font-size:13px;
                                          color:#64748b;
                                          line-height:1.7;">

                                    If you did not request this
                                    verification, you can safely
                                    ignore this email.

                                </p>

                                <p style="font-size:14px;">
                                    Regards,<br>
                                    <strong>TravelIQ Team</strong>
                                </p>

                            </td>
                        </tr>

                        <!-- FOOTER -->

                        <tr>
                            <td style="background:#f8fafc;
                                       padding:24px;
                                       text-align:center;
                                       border-top:1px solid #e2e8f0;">

                                <p style="font-size:14px;
                                          color:#0f172a;
                                          font-weight:bold;">
                                    TravelIQ
                                </p>

                                <p style="font-size:12px;
                                          color:#64748b;">
                                    Secure. Intelligent. Automated.
                                </p>

                                <p style="font-size:11px;
                                          color:#94a3b8;">
                                    This is an automated security email.
                                    Please do not reply.
                                </p>

                            </td>
                        </tr>

                    </table>

                </td>
            </tr>

        </table>

    </body>
    </html>
    """

    text = (
        f"{title}\n\n"
        f"Hi {name},\n\n"
        f"{description}\n\n"
        f"{button_text}:\n"
        f"{verification_url}\n\n"
        f"This link expires in "
        f"{TOKEN_EXPIRY_MINUTES} minutes "
        f"and can only be used once.\n\n"
        f"If you did not request this verification, "
        f"you can safely ignore this email.\n\n"
        f"Regards,\n"
        f"TravelIQ Team"
    )

    return {
        "subject": subject,
        "html": html,
        "text": text
    }