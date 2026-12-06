
import re

from app import db
from app.models import Plan


def get_csrf_token(client):
    response = client.get("/login")
    match = re.search(
        rb'name="csrf_token"[^>]*value="([^"]+)"',
        response.data,
    )

    assert match is not None
    return match.group(1).decode()


def test_csrf_rejects_missing_token(app):
    app.config["WTF_CSRF_ENABLED"] = True

    client = app.test_client()

    response = client.post(
        "/login",
        data={
            "email": "family@example.test",
            "password": "FamilyPassword!123",
        },
    )

    assert response.status_code == 400


def test_security_headers_are_present(client):
    response = client.get("/login")

    assert response.headers.get("X-Frame-Options") == "DENY"
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("Content-Security-Policy")
    assert response.headers.get("X-Request-ID")


def test_xss_payload_is_escaped(
    app,
    authenticated_client,
    user,
):
    payload = '<script>alert("xss")</script>'

    with app.app_context():
        plan = Plan(
            user_id=user,
            city="Prayagraj",
            language="en",
            aqi_value=150,
            aqi_band="Moderate",
            data_source="manual",
            used_fallback=True,
            summary=payload,
            health_note="General guidance.",
            household_data={},
            severe_symptoms_detected=False,
        )

        db.session.add(plan)
        db.session.commit()
        plan_id = plan.id

    response = authenticated_client.get(
        f"/plans/{plan_id}"
    )

    assert response.status_code == 200
    assert payload.encode() not in response.data
    assert b"&lt;script&gt;" in response.data
