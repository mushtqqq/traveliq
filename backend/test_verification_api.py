import os

os.environ["APP_ENV"] = "development"
os.environ["RATE_LIMIT_STORAGE_URI"] = "memory://"
os.environ["EMAIL_ENABLED"] = "false"

from datetime import datetime, timezone, timedelta

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

import auth
import verification_api as api

from database import Base, get_db

from models import (
    Agency,
    User,
    AgencySettings,
    EmailVerificationToken
)

from verification_service import hash_token


# ==========================================
# ISOLATED TEST DATABASE
# ==========================================

@pytest.fixture
def env(monkeypatch):

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSession = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False
    )

    Base.metadata.create_all(bind=engine)

    db = TestingSession()

    agency1 = Agency(
        name="Test Agency One",
        slug="test-agency-one"
    )

    agency2 = Agency(
        name="Test Agency Two",
        slug="test-agency-two"
    )

    db.add_all([agency1, agency2])
    db.flush()

    admin = User(
        agency_id=agency1.id,
        full_name="Test Admin",
        email="admin@example.com",
        hashed_password="unused-test-password",
        role="admin"
    )

    staff = User(
        agency_id=agency1.id,
        full_name="Test Staff",
        email="staff@example.com",
        hashed_password="unused-test-password",
        role="staff"
    )

    other_admin = User(
        agency_id=agency2.id,
        full_name="Other Admin",
        email="other@example.com",
        hashed_password="unused-test-password",
        role="admin"
    )

    settings1 = AgencySettings(
        agency_id=agency1.id,
        notification_email="notify@example.com"
    )

    settings2 = AgencySettings(
        agency_id=agency2.id,
        notification_email="other-notify@example.com"
    )

    db.add_all([
        admin,
        staff,
        other_admin,
        settings1,
        settings2
    ])

    db.commit()

    admin_id = admin.id
    staff_id = staff.id
    other_admin_id = other_admin.id
    agency1_id = agency1.id
    agency2_id = agency2.id

    db.close()

    current = {"user_id": admin_id}
    sent = []

    # Mock email delivery
    def fake_send(**kwargs):
        sent.append(kwargs)
        return {"success": True}

    monkeypatch.setattr(
        api,
        "send_verification_email",
        fake_send
    )

    monkeypatch.setattr(
        api,
        "email_enabled",
        lambda: True
    )

    def override_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    def override_user():
        session = TestingSession()
        try:
            user = session.get(
                User,
                current["user_id"]
            )
            session.expunge(user)
            return user
        finally:
            session.close()

    app = FastAPI()

    app.state.limiter = api.limiter

    app.add_exception_handler(
        RateLimitExceeded,
        _rate_limit_exceeded_handler
    )

    app.include_router(api.router)

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[auth.get_db] = override_db

    app.dependency_overrides[
        auth.get_current_user
    ] = override_user

    # Reset rate-limit counters between tests
    api.limiter.reset()

    with TestClient(app) as client:

        yield {
            "client": client,
            "session": TestingSession,
            "current": current,
            "sent": sent,
            "admin_id": admin_id,
            "staff_id": staff_id,
            "other_admin_id": other_admin_id,
            "agency1_id": agency1_id,
            "agency2_id": agency2_id
        }

    app.dependency_overrides.clear()

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


# ==========================================
# HELPERS
# ==========================================

def request_account(env):

    response = env["client"].post(
        "/verification/account/request"
    )

    assert response.status_code == 200, response.text

    return env["sent"][-1]["raw_token"]


def confirm_token(env, token):

    return env["client"].post(
        "/verification/confirm",
        json={"token": token}
    )


# ==========================================
# TEST 1: ACCOUNT VERIFICATION REQUEST
# ==========================================

def test_account_request(env):

    token = request_account(env)

    assert len(token) > 30

    with env["session"]() as db:

        record = db.query(
            EmailVerificationToken
        ).first()

        assert record is not None
        assert record.token_hash == hash_token(token)
        assert record.token_hash != token
        assert record.used_at is None
        assert record.revoked_at is None
        assert record.email == "admin@example.com"


# ==========================================
# TEST 2: SUCCESSFUL VERIFICATION
# ==========================================

def test_account_confirmation(env):

    token = request_account(env)

    response = confirm_token(env, token)

    assert response.status_code == 200, response.text

    with env["session"]() as db:

        user = db.get(User, env["admin_id"])

        assert user.email_verified is True
        assert user.email_verified_at is not None

        record = db.query(
            EmailVerificationToken
        ).first()

        assert record.used_at is not None


# ==========================================
# TEST 3: TOKEN REUSE PREVENTION
# ==========================================

def test_duplicate_token(env):

    token = request_account(env)

    assert confirm_token(
        env, token
    ).status_code == 200

    assert confirm_token(
        env, token
    ).status_code == 400


# ==========================================
# TEST 4: EXPIRED TOKEN
# ==========================================

def test_expired_token(env):

    token = request_account(env)

    with env["session"]() as db:

        record = db.query(
            EmailVerificationToken
        ).first()

        record.expires_at = (
            datetime.now(timezone.utc)
            - timedelta(minutes=1)
        )

        db.commit()

    response = confirm_token(env, token)

    assert response.status_code == 400

    with env["session"]() as db:

        user = db.get(User, env["admin_id"])

        assert user.email_verified is False


# ==========================================
# TEST 5: REVOKED TOKEN
# ==========================================

def test_revoked_token(env):

    token = request_account(env)

    with env["session"]() as db:

        record = db.query(
            EmailVerificationToken
        ).first()

        record.revoked_at = datetime.now(
            timezone.utc
        )

        db.commit()

    assert confirm_token(
        env, token
    ).status_code == 400


# ==========================================
# TEST 6: RESEND COOLDOWN
# ==========================================

def test_resend_cooldown(env):

    request_account(env)

    response = env["client"].post(
        "/verification/account/request"
    )

    assert response.status_code == 429
    assert "Retry-After" in response.headers

    assert len(env["sent"]) == 1


# ==========================================
# TEST 7: STAFF PERMISSION
# ==========================================

def test_staff_notification_permission(env):

    env["current"]["user_id"] = env["staff_id"]

    response = env["client"].post(
        "/verification/notification/request"
    )

    assert response.status_code == 403, response.text

    assert len(env["sent"]) == 0


# ==========================================
# TEST 8: TENANT STATUS ISOLATION
# ==========================================

def test_tenant_isolation(env):

    token = request_account(env)

    assert confirm_token(
        env, token
    ).status_code == 200

    env["current"]["user_id"] = (
        env["other_admin_id"]
    )

    response = env["client"].get(
        "/verification/status"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["account"]["email"] == (
        "other@example.com"
    )

    assert data["account"]["verified"] is False

    assert data["notification"]["email"] == (
        "other-notify@example.com"
    )


# ==========================================
# TEST 9: EMAIL FAILURE ROLLBACK
# ==========================================

def test_email_failure_rollback(env, monkeypatch):

    def failed_email(**kwargs):
        return {"success": False}

    monkeypatch.setattr(
        api,
        "send_verification_email",
        failed_email
    )

    response = env["client"].post(
        "/verification/account/request"
    )

    assert response.status_code == 503

    with env["session"]() as db:

        count = db.query(
            EmailVerificationToken
        ).count()

        assert count == 0


# ==========================================
# TEST 10: NOTIFICATION VERIFICATION
# ==========================================

def test_notification_verification(env):

    response = env["client"].post(
        "/verification/notification/request"
    )

    assert response.status_code == 200, response.text

    token = env["sent"][-1]["raw_token"]

    assert env["sent"][-1]["recipient"] == (
        "notify@example.com"
    )

    response = confirm_token(env, token)

    assert response.status_code == 200, response.text

    with env["session"]() as db:

        settings = db.query(
            AgencySettings
        ).filter_by(
            agency_id=env["agency1_id"]
        ).first()

        assert settings.notification_email_verified
        assert settings.notification_email_verified_at

        other = db.query(
            AgencySettings
        ).filter_by(
            agency_id=env["agency2_id"]
        ).first()

        assert not other.notification_email_verified

        user = db.get(User, env["admin_id"])

        assert not user.email_verified


# ==========================================
# TEST 11: ALREADY VERIFIED ACCOUNT
# ==========================================

def test_already_verified_account(env):

    token = request_account(env)

    assert confirm_token(
        env, token
    ).status_code == 200

    response = env["client"].post(
        "/verification/account/request"
    )

    assert response.status_code == 409


# ==========================================
# TEST 12: INVALID TOKEN
# ==========================================

def test_invalid_token(env):

    response = confirm_token(
        env,
        "invalid-test-token"
    )

    assert response.status_code == 400


# ==========================================
# TEST 13: EMPTY TOKEN
# ==========================================

def test_empty_token(env):

    response = confirm_token(env, "")

    assert response.status_code == 422


# ==========================================
# TEST 14: STAFF STATUS PRIVACY
# ==========================================

def test_staff_status_privacy(env):

    env["current"]["user_id"] = env["staff_id"]

    response = env["client"].get(
        "/verification/status"
    )

    assert response.status_code == 200

    assert response.json()["notification"] is None


# ==========================================
# TEST 15: DISABLED EMAIL PROTECTION
# ==========================================

def test_email_disabled(env, monkeypatch):

    monkeypatch.setattr(
        api,
        "email_enabled",
        lambda: False
    )

    response = env["client"].post(
        "/verification/account/request"
    )

    assert response.status_code == 503
    assert len(env["sent"]) == 0