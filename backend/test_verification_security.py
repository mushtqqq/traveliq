from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs

from verification_delivery import (
    build_verification_url,
    send_verification_email
)

from verification_email import build_verification_email


passed = 0


def check(condition, message):
    global passed

    assert condition, message

    passed += 1
    print(f"PASS: {message}")


def expect_error(function, message):
    try:
        function()
    except ValueError:
        check(True, message)
    else:
        raise AssertionError(message)


# ==========================================
# URL SECURITY
# ==========================================

url = build_verification_url("test-token-123")

check(
    url.startswith("https://"),
    "HTTPS verification URL"
)

expect_error(
    lambda: build_verification_url(""),
    "Empty token rejected"
)

expect_error(
    lambda: build_verification_url("x" * 257),
    "Oversized token rejected"
)

special_token = "abc&test=123"

encoded_url = build_verification_url(special_token)

check(
    parse_qs(urlsplit(encoded_url).query)["token"][0]
    == special_token,
    "Token safely URL encoded"
)


# ==========================================
# UNSAFE FRONTEND CONFIGURATION
# ==========================================

invalid_urls = [
    "http://example.com",
    "javascript:alert(1)",
    "https://user:password@example.com",
    "https://example.com?redirect=test",
    "https://example.com#fragment",
    "https://example.com/unsafe-path"
]

for invalid_url in invalid_urls:

    with patch.dict(
        "os.environ",
        {"VERIFICATION_FRONTEND_URL": invalid_url}
    ):

        expect_error(
            lambda: build_verification_url("test-token"),
            f"Unsafe frontend URL rejected: {invalid_url}"
        )


# ==========================================
# EMAIL TEMPLATE SECURITY
# ==========================================

email = build_verification_email(
    full_name="<script>alert(1)</script>",
    verification_url=url,
    purpose="account"
)

check(
    "<script>" not in email["html"],
    "HTML injection prevented"
)

check(
    "30 minutes" in email["text"],
    "Token expiry notice included"
)

check(
    "only be used once" in email["text"],
    "Single-use security notice included"
)

expect_error(
    lambda: build_verification_email(
        "Test",
        url,
        "invalid-purpose"
    ),
    "Invalid verification purpose rejected"
)

expect_error(
    lambda: build_verification_email(
        "Test",
        "http://example.com",
        "account"
    ),
    "Insecure email link rejected"
)


# ==========================================
# DELIVERY VALIDATION
# ==========================================

expect_error(
    lambda: send_verification_email(
        "",
        "Test",
        "test-token",
        "account"
    ),
    "Missing recipient rejected"
)

expect_error(
    lambda: send_verification_email(
        "test@example.com",
        "Test",
        "test-token",
        "invalid"
    ),
    "Invalid delivery purpose rejected"
)


print(f"\n{passed}/17 verification security tests passed")