
from fastapi.testclient import TestClient
from main import app
from rate_limiter import limiter


def test_login_rate_limit():
    limiter.reset()

    try:
        with TestClient(app) as client:
            for _ in range(5):
                response = client.post(
                    "/auth/login",
                    data={
                        "username": "unknown@example.com",
                        "password": "InvalidPassword123!"
                    }
                )

                assert response.status_code == 401

            response = client.post(
                "/auth/login",
                data={
                    "username": "unknown@example.com",
                    "password": "InvalidPassword123!"
                }
            )

            assert response.status_code == 429
    finally:
        limiter.reset()


def test_registration_rate_limit():
    limiter.reset()

    try:
        with TestClient(app) as client:
            for _ in range(3):
                response = client.post(
                    "/auth/register",
                    json={
                        "agency_name": "Test Agency",
                        "full_name": "Test Admin",
                        "email": "invalid-email",
                        "password": "TestPassword123!"
                    }
                )

                assert response.status_code == 400

            response = client.post(
                "/auth/register",
                json={
                    "agency_name": "Test Agency",
                    "full_name": "Test Admin",
                    "email": "invalid-email",
                    "password": "TestPassword123!"
                }
            )

            assert response.status_code == 429
    finally:
        limiter.reset()


from unittest.mock import patch
from io import BytesIO
from uuid import uuid4


def get_test_headers(client):
    limiter.reset()

    response = client.post(
        "/auth/register",
        json={
            "agency_name": "Rate Limit Test Agency",
            "full_name": "Test Administrator",
            "email": f"test-{uuid4().hex}@example.com",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 201, response.text

    return {
        "Authorization":
            f"Bearer {response.json()['access_token']}"
    }


def test_itinerary_rate_limit():
    limiter.reset()

    try:
        with TestClient(app) as client:
            headers = get_test_headers(client)

            payload = {
                "destination": "Goa",
                "days": 3,
                "travellers": 2,
                "budget": 25000,
                "travel_style": "Leisure",
                "preferences": ""
            }

            with patch(
                "main.generate_itinerary",
                return_value="Test itinerary"
            ) as mock_ai:

                for _ in range(10):
                    response = client.post(
                        "/generate-itinerary",
                        json=payload,
                        headers=headers
                    )
                    assert response.status_code == 200

                response = client.post(
                    "/generate-itinerary",
                    json=payload,
                    headers=headers
                )

                assert response.status_code == 429
                assert mock_ai.call_count == 10

    finally:
        limiter.reset()


def test_quotation_rate_limit():
    limiter.reset()

    try:
        with TestClient(app) as client:
            headers = get_test_headers(client)

            payload = {
                "agency_name": "Test Agency",
                "customer_name": "Test Customer",
                "destination": "Goa",
                "days": 3,
                "travellers": 2,
                "base_cost": 20000,
                "margin": 10,
                "itinerary": "Test itinerary",
                "terms": "Test terms"
            }

            with patch(
                "main.generate_quotation",
                side_effect=lambda **kwargs: BytesIO(
                    b"%PDF-1.4 Test PDF"
                )
            ) as mock_pdf:

                for _ in range(20):
                    response = client.post(
                        "/generate-quotation",
                        json=payload,
                        headers=headers
                    )
                    assert response.status_code == 200

                response = client.post(
                    "/generate-quotation",
                    json=payload,
                    headers=headers
                )

                assert response.status_code == 429
                assert mock_pdf.call_count == 20

    finally:
        limiter.reset()
