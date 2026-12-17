from datetime import UTC, datetime, timedelta
import os
import shutil

import pytest

os.environ.update(
    RESEND_API_KEY="",
    DATABASE_URL="sqlite:///./test_civicmind.db",
    UPLOAD_DIR="./test_uploads",
    CLASSIFIER="mock",
    JWT_SECRET="test-secret-not-for-production-0123456789",
    RATE_LIMIT_PER_MIN="100000",
    WARDS_GEOJSON="app/data/wards.geojson",
)

from fastapi.testclient import TestClient
from types import SimpleNamespace
from app.config import Settings, get_settings
from app import models
from app.db import Base, SessionLocal, engine
from app.main import app, create_app
from app.security import hash_password

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32
KORAMANGALA = (12.9352, 77.6245)
PW = "correct-horse-1"


def _mkuser(db, email, role, dept=None, name=None):
    u = models.User(email=email, password_hash=hash_password(PW), full_name=name or email.split("@")[0],
                    phone="9876543210", address="1 Test Street", pincode="560001", role=role, department=dept)
    db.add(u)
    db.commit()


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    shutil.rmtree("./test_uploads", ignore_errors=True)
    db = SessionLocal()
    _mkuser(db, "boss@x.test", "commissioner")
    _mkuser(db, "roads@x.test", "officer", "road")
    _mkuser(db, "waste@x.test", "officer", "garbage")
    db.close()
    return TestClient(app)


def login(client, email, pw=PW):
    r = client.post("/api/v1/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def register(client, email="cit@x.test", **over):
    body = {"full_name": "Test Citizen", "email": email, "phone": "9876543210",
            "address": "12 Test Street, Bengaluru", "pincode": "560034", "password": PW}
    body.update(over)
    return client.post("/api/v1/auth/register", json=body)


def citizen(client, email="cit@x.test"):
    r = register(client, email)
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def report(client, h, title="Pothole on road", text="huge pothole near the junction", where=KORAMANGALA, **kw):
    data = {"title": title, "text": text, "lat": where[0], "lon": where[1]}
    files = kw.get("files")
    return client.post("/api/v1/complaints", data=data, files=files, headers=h)


# ---------- accounts ----------

def test_register_validates_fields(client):
    assert register(client, phone="12345").status_code == 422
    assert register(client, pincode="12").status_code == 422
    assert register(client, password="short").status_code == 422
    assert register(client, email="not-an-email").status_code == 422
    assert register(client).status_code == 201
    assert register(client).status_code == 409


def test_register_never_creates_officers(client):
    r = register(client, "sneaky@x.test", role="commissioner", department="road")
    assert r.json()["user"]["role"] == "citizen"


def test_login(client):
    citizen(client)
    assert client.post("/api/v1/auth/login", json={"email": "cit@x.test", "password": "wrong-password"}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "nobody@x.test", "password": PW}).status_code == 401
    me = client.get("/api/v1/auth/me", headers=login(client, "cit@x.test")).json()
    assert me["role"] == "citizen" and "password" not in str(me)
def test_change_password(client):
    citizen(client)

    # Unauthenticated users cannot change passwords.
    assert client.post(
        "/api/v1/auth/change-password",
        json={"new_password": "NewSecure123"},
    ).status_code == 401

    # Authenticated users can change their password.
    headers = login(client, "cit@x.test")
    response = client.post(
        "/api/v1/auth/change-password",
        json={"new_password": "NewSecure123"},
        headers=headers,
    )
    assert response.status_code == 200

    # New password works; old password no longer works.
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "cit@x.test", "password": "NewSecure123"},
    ).status_code == 200

    assert client.post(
        "/api/v1/auth/login",
        json={"email": "cit@x.test", "password": PW},
    ).status_code == 401


def test_endpoints_need_login_and_right_role(client):
    assert client.get("/api/v1/complaints/mine").status_code == 401
    assert client.get("/api/v1/officer/complaints").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    cit = citizen(client)
    assert client.get("/api/v1/officer/complaints", headers=cit).status_code == 403
    assert client.post("/api/v1/complaints", data={"title": "abc", "lat": 1, "lon": 1}, headers=login(client, "boss@x.test")).status_code == 403


# ---------- reporting ----------

def test_text_only_issue_is_classified_routed_and_acknowledged(client):
    h = citizen(client)
    r = report(client, h)
    assert r.status_code == 201, r.text
    j = r.json()
    assert "forwarded" in j["message"] and "Roads" in j["message"] and "angala" in j["message"]
    c = j["complaint"]
    assert c["category"] == "road" and c["ward_name"].startswith("Kormangala") and c["ward_name"].endswith("(South)")
    assert c["status"] == "submitted" and c["progress"] == 10
    assert c["priority_label"] in ("Fix immediately", "High priority", "Medium priority", "Low priority")
    assert c["events"][0]["status"] == "submitted"


def test_needs_text_or_photo_and_validates_photo(client):
    h = citizen(client)
    assert report(client, h, text="short").status_code == 422
    bad = report(client, h, text="", files={"photo": ("x.png", b"not an image at all", "image/png")})
    assert bad.status_code == 415
    ok = report(client, h, text="", title="Garbage heap", files={"photo": ("x.png", PNG, "image/png")})
    assert ok.status_code == 201 and ok.json()["complaint"]["has_photo"]


def test_my_issues_and_privacy(client):
    a, b = citizen(client, "a@x.test"), citizen(client, "b@x.test")
    cid = report(client, a).json()["complaint"]["id"]
    assert [c["id"] for c in client.get("/api/v1/complaints/mine", headers=a).json()] == [cid]
    assert client.get("/api/v1/complaints/mine", headers=b).json() == []
    assert client.get(f"/api/v1/complaints/{cid}", headers=b).status_code == 404
    assert client.get(f"/api/v1/complaints/{cid}", headers=a).status_code == 200


def test_issue_next_to_school_or_hospital_ranks_higher(client):
    import json

    with open("app/data/pois.json", encoding="utf-8") as f:
        pois = json.load(f)["pois"]
    lat, lon, _ = pois[0]
    h = citizen(client)
    near = report(client, h, where=(lat, lon)).json()["complaint"]
    far = report(client, h, where=(12.80, 77.40)).json()["complaint"]  # outside the built-up area
    assert near["priority_explain"]["poi_proximity"] > 0
    assert far["priority_explain"]["poi_proximity"] == 0
    assert near["priority_score"] > far["priority_score"]


def test_outside_city_has_no_ward(client):
    h = citizen(client)
    c = report(client, h, where=(12.2958, 76.6394)).json()["complaint"]
    assert c["ward_id"] is None


# ---------- officer workflow ----------

def test_department_scoping(client):
    h = citizen(client)
    road = report(client, h).json()["complaint"]["id"]
    report(client, h, title="Garbage dump", text="garbage dump not collected", where=(12.95, 77.60))
    roads, waste, boss = (login(client, e) for e in ("roads@x.test", "waste@x.test", "boss@x.test"))
    assert {c["category"] for c in client.get("/api/v1/officer/complaints", headers=roads).json()} == {"road"}
    assert {c["category"] for c in client.get("/api/v1/officer/complaints", headers=boss).json()} == {"road", "garbage"}
    assert client.post(f"/api/v1/officer/complaints/{road}/transition", json={"status": "approved"}, headers=waste).status_code == 403
    assert client.get(f"/api/v1/complaints/{road}", headers=waste).status_code == 403


def test_full_lifecycle_updates_citizen_progress_and_notifies(client):
    h = citizen(client)
    cid = report(client, h).json()["complaint"]["id"]
    roads = login(client, "roads@x.test")
    t = lambda st, note="": client.post(f"/api/v1/officer/complaints/{cid}/transition", json={"status": st, "note": note}, headers=roads)

    assert t("resolved").status_code == 422  # cannot skip steps
    assert t("approved", "verified").json()["progress"] == 35
    assert t("in_progress", "crew assigned").json()["progress"] == 65
    done = t("resolved", "filled").json()
    assert done["progress"] == 100 and done["status_label"] == "Done"
    assert t("approved").status_code == 422  # terminal

    mine = client.get("/api/v1/complaints/mine", headers=h).json()[0]
    assert mine["status"] == "resolved" and mine["progress"] == 100
    detail = client.get(f"/api/v1/complaints/{cid}", headers=h).json()
    assert [e["status"] for e in detail["events"]] == ["submitted", "approved", "in_progress", "resolved"]
    msgs = [n["message"] for n in client.get("/api/v1/notifications", headers=h).json()]
    assert any("Done" in m for m in msgs) and any("Approved" in m for m in msgs)


def test_reject_needs_reason(client):
    h = citizen(client)
    cid = report(client, h).json()["complaint"]["id"]
    boss = login(client, "boss@x.test")
    url = f"/api/v1/officer/complaints/{cid}/transition"
    assert client.post(url, json={"status": "rejected", "note": ""}, headers=boss).status_code == 422
    r = client.post(url, json={"status": "rejected", "note": "Not a municipal matter"}, headers=boss)
    assert r.json()["status"] == "rejected" and r.json()["progress"] == 0


def test_duplicates_merge_raise_priority_and_follow_status(client):
    a, b = citizen(client, "a@x.test"), citizen(client, "b@x.test")
    first = report(client, a).json()["complaint"]
    second = report(client, b, where=(KORAMANGALA[0] + 0.00001, KORAMANGALA[1])).json()
    assert second["merged"] and second["complaint"]["duplicate_of"] == first["id"]
    assert second["complaint"]["report_count"] == 2
    roads = login(client, "roads@x.test")
    assert len(client.get("/api/v1/officer/complaints", headers=roads).json()) == 1  # one ticket, not two
    client.post(f"/api/v1/officer/complaints/{first['id']}/transition", json={"status": "approved"}, headers=roads)
    assert client.get("/api/v1/complaints/mine", headers=b).json()[0]["status"] == "approved"
    assert any("Approved" in n["message"] for n in client.get("/api/v1/notifications", headers=b).json())


def test_far_apart_not_merged(client):
    h = citizen(client)
    report(client, h)
    far = report(client, h, where=(12.9452, 77.6245)).json()
    assert not far["merged"]


def test_filters_categories_and_search(client):
    h = citizen(client)
    report(client, h)
    report(client, h, title="Garbage dump", text="garbage dump not collected", where=(12.95, 77.60))
    report(client, h, title="Strange thing", text="something odd is happening here", where=(12.97, 77.62))
    boss = login(client, "boss@x.test")
    cats = {c["category"]: c for c in client.get("/api/v1/officer/categories", headers=boss).json()}
    assert cats["road"]["active"] == 1 and cats["garbage"]["total"] == 1 and "unclear" in cats
    assert len(client.get("/api/v1/officer/complaints?category=garbage", headers=boss).json()) == 1
    assert len(client.get("/api/v1/officer/complaints?q=pothole", headers=boss).json()) == 1
    assert client.get("/api/v1/officer/complaints?priority=bogus", headers=boss).status_code == 422
    assert client.get("/api/v1/officer/complaints?status=bogus", headers=boss).status_code == 422
    lvl = client.get("/api/v1/officer/complaints", headers=boss).json()[0]["priority_level"]
    assert all(c["priority_level"] == lvl for c in client.get(f"/api/v1/officer/complaints?priority={lvl}", headers=boss).json())


def test_only_commissioner_can_recategorise(client):
    h = citizen(client)
    cid = report(client, h, title="Strange thing", text="something odd is happening here").json()["complaint"]["id"]
    roads, boss = login(client, "roads@x.test"), login(client, "boss@x.test")
    assert client.patch(f"/api/v1/officer/complaints/{cid}/category", json={"category": "road"}, headers=roads).status_code == 403
    r = client.patch(f"/api/v1/officer/complaints/{cid}/category", json={"category": "road"}, headers=boss)
    assert r.status_code == 200 and r.json()["category"] == "road"
    assert client.patch(f"/api/v1/officer/complaints/{cid}/category", json={"category": "nope"}, headers=boss).status_code == 422

def test_forgot_password_existing_email_returns_token(client):
    response = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "boss@x.test"},
    )

    assert response.status_code == 200
    assert "development_reset_token" in response.json()


def test_forgot_password_unknown_email(client):
    response = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "unknown@x.test"},
    )

    assert response.status_code == 200
    assert "development_reset_token" not in response.json()


def test_password_reset_success_and_single_use(client):
    response = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "boss@x.test"},
    )
    token = response.json()["development_reset_token"]

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": token,
            "new_password": "new-secure-password-123",
        },
    )
    assert reset.status_code == 200

    # The new password works.
    assert client.post(
        "/api/v1/auth/login",
        json={
            "email": "boss@x.test",
            "password": "new-secure-password-123",
        },
    ).status_code == 200

    # The old password no longer works.
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "boss@x.test", "password": PW},
    ).status_code == 401

    # The same reset token cannot be reused.
    repeated = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": token,
            "new_password": "another-secure-password-123",
        },
    )
    assert repeated.status_code == 400


def test_password_reset_rejects_expired_token(client):
    response = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "boss@x.test"},
    )
    token = response.json()["development_reset_token"]

    db = SessionLocal()
    try:
        record = db.query(models.PasswordResetToken).first()
        record.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.commit()
    finally:
        db.close()

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": token,
            "new_password": "new-secure-password-123",
        },
    )
    assert reset.status_code == 400

def test_phone_otp_resend_cooldown(client, monkeypatch):
    register(client)

    settings = Settings(
        env="dev",
        database_url="sqlite:///./test_civicmind.db",
        connectotp_api_key="fake-test-key",
    )
    monkeypatch.setitem(
        app.dependency_overrides,
        get_settings,
        lambda: settings,
    )

    calls = []
    monkeypatch.setattr(
        "app.routers.auth.requests.post",
        lambda *args, **kwargs: (
            calls.append(True) or SimpleNamespace(status_code=202)
        ),
    )

    first = client.post(
        "/api/v1/auth/phone/request-otp",
        json={"phone": "9876543210"},
    )
    assert first.status_code == 200, first.text
    db = SessionLocal()
    try:
        count = db.query(models.PhoneOTPRequest).filter(
            models.PhoneOTPRequest.phone == "9876543210"
        ).count()
        assert count == 1
    finally:
        db.close()

    second = client.post(
        "/api/v1/auth/phone/request-otp",
        json={"phone": "9876543210"},
    )
    assert second.status_code == 429, second.text
    assert len(calls) == 1


def test_phone_otp_hourly_limit(client, monkeypatch):
    register(client)

    settings = Settings(
        env="dev",
        database_url="sqlite:///./test_civicmind.db",
        connectotp_api_key="fake-test-key",
    )
    monkeypatch.setitem(
        app.dependency_overrides,
        get_settings,
        lambda: settings,
    )

    now = datetime.now(UTC)
    db = SessionLocal()
    try:
        for minutes_ago in (2, 4, 6, 8):
            db.add(
                models.PhoneOTPRequest(
                    phone="9876543210",
                    created_at=now - timedelta(minutes=minutes_ago),
                )
            )
        db.commit()
    finally:
        db.close()

    calls = []
    monkeypatch.setattr(
        "app.routers.auth.requests.post",
        lambda *args, **kwargs: (
            calls.append(True) or SimpleNamespace(status_code=202)
        ),
    )

    response = client.post(
        "/api/v1/auth/phone/request-otp",
        json={"phone": "9876543210"},
    )

    assert response.status_code == 429, response.text
    assert "Hourly OTP request limit" in response.text
    assert len(calls) == 0
def test_production_rejects_auto_create_tables(monkeypatch):
    settings = Settings(
        env="production",
        database_url="postgresql://test:test@localhost/test",
        jwt_secret="test-secret-not-for-production-0123456789",
        auto_create_tables=True,
    )

    monkeypatch.setattr(
        "app.main.get_settings",
        lambda: settings,
    )

    with pytest.raises(
        RuntimeError,
        match="AUTO_CREATE_TABLES=false",
    ):
        create_app()