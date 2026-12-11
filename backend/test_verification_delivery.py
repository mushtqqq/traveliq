from unittest.mock import patch

from verification_delivery import (
    send_verification_email
)


with patch(
    "verification_delivery.send_email"
) as mock_send:

    mock_send.return_value = {
        "success": True,
        "status": "Sent",
        "message_id": "test-message"
    }

    result = send_verification_email(
        recipient="test@example.com",
        full_name="Mushtaq",
        raw_token="test-token-123",
        purpose="account"
    )

    assert result["success"] is True

    first = mock_send.call_args.kwargs

    assert first["recipient"] == "test@example.com"
    assert "Verify" in first["subject"]
    assert "test-token-123" in first["html"]
    assert "test-token-123" in first["text"]
    assert "test-token-123" not in first["event_key"]

    print("PASS: Account verification email")
    print("PASS: HTML template")
    print("PASS: Plain-text fallback")
    print("PASS: Raw token excluded from event key")

    send_verification_email(
        recipient="test@example.com",
        full_name="Mushtaq",
        raw_token="test-token-123",
        purpose="account"
    )

    second = mock_send.call_args.kwargs

    assert first["event_key"] == second["event_key"]

    print("PASS: Stable idempotency key")

    send_verification_email(
        recipient="test@example.com",
        full_name="Mushtaq",
        raw_token="test-token-456",
        purpose="notification"
    )

    third = mock_send.call_args.kwargs

    assert first["event_key"] != third["event_key"]
    assert "notification" in third["subject"].lower()

    print("PASS: Notification verification email")
    print("PASS: Unique verification event key")

    print("\n7/7 verification delivery tests passed")