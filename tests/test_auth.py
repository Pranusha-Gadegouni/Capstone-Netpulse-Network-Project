from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.config import JWT_ALGORITHM, JWT_SECRET_KEY
from app.db.database import Base, get_session
from app.db.models import UserRow
from app.main import create_app
from app.security import create_access_token, hash_password, verify_password


@pytest.fixture
def auth_client(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'auth.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add_all([
            UserRow(username="admin", hashed_password=hash_password("admin-test-password"), role="admin"),
            UserRow(username="viewer", hashed_password=hash_password("viewer-test-password"), role="viewer"),
            UserRow(username="inactive", hashed_password=hash_password("inactive-test-password"), role="viewer", is_active=False),
            UserRow(username="broken", hashed_password="invalid", role="viewer"),
        ])

    def override_session():
        with factory() as session:
            try:
                yield session
                session.commit()
            except Exception:
                session.rollback()
                raise

    app = create_app(database_engine=engine)
    app.dependency_overrides[get_session] = override_session
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, factory
    engine.dispose()


def login(client, username, password):
    return client.post("/auth/login", json={"username": username, "password": password})


def test_login_profile_and_permissions(auth_client):
    client, factory = auth_client
    assert client.get("/health").status_code == 200
    assert client.get("/docs").status_code == 200
    for username, password in [("missing", "wrong"), ("admin", "wrong"), ("inactive", "inactive-test-password"), ("broken", "wrong")]:
        response = login(client, username, password)
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        assert response.json() == {"detail": "Invalid credentials or token"}
    assert not verify_password("anything", "broken")
    viewer_token = login(client, "viewer", "viewer-test-password").json()["access_token"]
    viewer = {"Authorization": f"Bearer {viewer_token}"}
    profile = client.get("/auth/me", headers=viewer)
    assert profile.status_code == 200
    assert profile.json()["role"] == "viewer"
    assert "hashed_password" not in profile.json()
    for path in ["/devices", "/alerts", "/analytics/devices"]:
        assert client.get(path, headers=viewer).status_code == 200
    payload = {"name": "Test", "device_type": "router", "ip_address": "192.168.10.1"}
    assert client.post("/devices", json=payload, headers=viewer).status_code == 403
    admin_token = login(client, "admin", "admin-test-password").json()["access_token"]
    admin = {"Authorization": f"Bearer {admin_token}"}
    created = client.post("/devices", json=payload, headers=admin)
    assert created.status_code == 201
    path = f"/devices/{created.json()['device_id']}/status"
    assert client.patch(path, json={"status": "offline"}, headers=viewer).status_code == 403
    assert client.patch(path, json={"status": "offline"}, headers=admin).status_code == 200
    with factory.begin() as session:
        session.scalar(select(UserRow).where(UserRow.username == "viewer")).role = "admin"
    assert client.post("/devices", json=payload, headers=viewer).status_code == 201
    with factory.begin() as session:
        user = session.scalar(select(UserRow).where(UserRow.username == "viewer"))
        user.is_active = False
    assert client.get("/auth/me", headers=viewer).status_code == 401
    with factory.begin() as session:
        session.delete(session.scalar(select(UserRow).where(UserRow.username == "viewer")))
    assert client.get("/auth/me", headers=viewer).status_code == 401
    with factory.begin() as session:
        session.add(UserRow(username="replacement", hashed_password="unused", role="viewer"))
    assert client.get("/auth/me", headers=viewer).status_code == 401


def test_invalid_tokens_and_safe_validation(auth_client):
    client, _ = auth_client
    now = datetime.now(timezone.utc)
    expired = jwt.encode({"sub": "1", "iat": now - timedelta(hours=1), "exp": now - timedelta(minutes=1)}, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    missing_claim = jwt.encode({"sub": "1", "exp": now + timedelta(minutes=1)}, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    wrong_signature = jwt.encode({"sub": "1", "iat": now, "exp": now + timedelta(minutes=1)}, "x" * 32, algorithm=JWT_ALGORITHM)
    for token in [None, "invalid", expired, missing_claim, wrong_signature]:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        response = client.get("/devices", headers=headers)
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
    secret = "sensitive-password-should-not-be-reflected"
    response = client.post("/auth/login", json={"username": "", "password": secret})
    assert response.status_code == 422
    assert secret not in response.text


def test_security_headers_and_cors(auth_client):
    client, _ = auth_client
    response = client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    for origin in ["http://localhost:5173", "http://127.0.0.1:5173"]:
        response = client.options("/devices", headers={"Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "authorization,content-type"})
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin
    response = client.options("/devices", headers={"Origin": "https://example.com", "Access-Control-Request-Method": "POST"})
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_deleted_highest_user_id_is_not_reused(auth_client):
    client, factory = auth_client
    with factory.begin() as session:
        user = session.scalar(select(UserRow).where(UserRow.username == "broken"))
        old_id = user.id
        token = create_access_token(old_id)
        session.delete(user)
    with factory.begin() as session:
        replacement = UserRow(username="replacement", hashed_password="unused", role="viewer")
        session.add(replacement)
        session.flush()
        assert replacement.id > old_id
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401