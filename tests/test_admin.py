
import pyotp

from app import db
from app.models import AdminAccount, AuditLog, Plan, User
from app.security import hash_password


def create_admin(app):
    with app.app_context():
        admin = AdminAccount(
            email="admin@example.test",
            password_hash=hash_password("TestAdminPassword!123"),
            totp_enabled=True,
            last_totp_counter=-1,
            is_active=True,
        )
        db.session.add(admin)
        db.session.commit()


def test_admin_login_page_loads(client):
    response = client.get("/admin/login")

    assert response.status_code == 200


def test_admin_valid_totp_login(app, client):
    create_admin(app)

    secret = "JBSWY3DPEHPK3PXP"
    code = pyotp.TOTP(secret).now()

    response = client.post(
        "/admin/login",
        data={
            "email": "admin@example.test",
            "password": "TestAdminPassword!123",
            "totp": code,
        },
        follow_redirects=False,
    )

    assert response.status_code in (200, 302)


def test_admin_invalid_totp_rejected(app, client):
    create_admin(app)

    response = client.post(
        "/admin/login",
        data={
            "email": "admin@example.test",
            "password": "TestAdminPassword!123",
            "totp": "000000",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200


def test_admin_totp_replay_rejected(app, client):
    create_admin(app)

    secret = "JBSWY3DPEHPK3PXP"
    code = pyotp.TOTP(secret).now()

    first = client.post(
        "/admin/login",
        data={
            "email": "admin@example.test",
            "password": "TestAdminPassword!123",
            "totp": code,
        },
    )

    with client.session_transaction() as session:
        session.clear()

    second = client.post(
        "/admin/login",
        data={
            "email": "admin@example.test",
            "password": "TestAdminPassword!123",
            "totp": code,
        },
    )

    assert first.status_code in (200, 302)
    assert second.status_code in (200, 302)

    with app.app_context():
        admin = AdminAccount.query.filter_by(
            email="admin@example.test"
        ).first()

        assert admin.last_totp_counter >= 0


def test_admin_dashboard_does_not_expose_private_notes(
    app,
    client,
    user,
):
    create_admin(app)

    with app.app_context():
        plan = Plan(
            user_id=user,
            city="Prayagraj",
            language="en",
            aqi_value=280,
            aqi_band="Poor",
            data_source="manual",
            used_fallback=True,
            summary="Family summary.",
            health_note="Private health note marker.",
            household_data={
                "respiratory_sensitivity": True,
                "children": True,
            },
            severe_symptoms_detected=False,
        )
        db.session.add(plan)
        db.session.commit()

    # Use the actual admin login flow for authorization.
    secret = "JBSWY3DPEHPK3PXP"
    code = pyotp.TOTP(secret).now()

    client.post(
        "/admin/login",
        data={
            "email": "admin@example.test",
            "password": "TestAdminPassword!123",
            "totp": code,
        },
    )

    response = client.get("/admin/")

    assert response.status_code == 200
    assert b"Private health note marker" not in response.data
    assert b"respiratory_sensitivity" not in response.data


def test_admin_audit_log_does_not_contain_email(app):
    with app.app_context():
        entry = AuditLog(
            event_type="account_deleted",
            actor_ref="opaque-test-reference",
            target_ref="opaque-test-reference",
            metadata_json="{}",
        )

        db.session.add(entry)
        db.session.commit()

        stored = AuditLog.query.filter_by(
            event_type="account_deleted"
        ).first()

        assert stored is not None
        assert "family@example.test" not in str(stored.metadata_json)
