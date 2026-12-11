import os
import sys
import tempfile
import secrets
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
if any(m in sys.modules for m in ('database', 'main', 'auth')):
    raise RuntimeError('Application imported before test isolation')
_temp = tempfile.TemporaryDirectory(prefix='traveliq-tests-')
_db = Path(_temp.name) / 'test.db'
os.environ.update(DATABASE_URL='sqlite:///' + _db.as_posix(),
                  EMAIL_ENABLED='false', EMAIL_DEMO_MODE='true',
                  PUBLIC_ENQUIRY_ENABLED='true', JWT_SECRET_KEY=secrets.token_hex(32))
from database import engine
if engine.url.get_backend_name() != 'sqlite' or Path(engine.url.database).resolve() != _db.resolve():
    raise RuntimeError('Unsafe database configuration')
from main import app
from models import Base
from fastapi.testclient import TestClient

@pytest.fixture(scope='session')
def client():
    with TestClient(app) as c:
        yield c

@pytest.fixture(scope='session')
def agencies(client):
    result = []
    for name, email in [('Alpha Travels','alpha@example.com'), ('Beta Travels','beta@example.com')]:
        payload = dict(agency_name=name, full_name='Test Admin', email=email, password='Test-Only-Password-123!')
        r = client.post('/auth/register', json=payload)
        assert r.status_code == 201, r.text
        data = r.json()
        result.append(dict(payload=payload, user=data['user'], headers={'Authorization': 'Bearer '+data['access_token']}))
    return result

def pytest_sessionfinish(session, exitstatus):
    engine.dispose()
    _temp.cleanup()
