
import os
import pytest

from app import create_app, db
from app.models import User, Plan, PlanAction


@pytest.fixture()
def app(tmp_path):
    database_path = tmp_path / "test.db"

    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-only-secret-key-not-for-production",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database_path}",
        "DATABASE_URL": f"sqlite:///{database_path}",
        "WTF_CSRF_ENABLED": False,
        "RATELIMIT_ENABLED": False,
        "RATELIMIT_STORAGE_URI": "memory://",
        "PERMANENT_SESSION_LIFETIME_SECONDS": 1800,
        "GEMINI_API_KEY": "",
        "WAQI_API_TOKEN": "",
        "ADMIN_EMAIL": "admin@example.test",
        "ADMIN_PASSWORD": "TestAdminPassword!123",
        "ADMIN_TOTP_SECRET": "JBSWY3DPEHPK3PXP",
        "ADMIN_TOTP_REQUIRED": True,
    })

    with application.app_context():
        db.drop_all()
        db.create_all()

    yield application

    with application.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def user(app):
    from app.security import hash_password

    with app.app_context():
        account = User(
            email="family@example.test",
            password_hash=hash_password("FamilyPassword!123"),
            is_active=True,
        )

        db.session.add(account)
        db.session.commit()
        db.session.refresh(account)

        return account.id


@pytest.fixture()
def authenticated_client(client, user):
    with client.session_transaction() as session:
        session["user_id"] = user
        session["_permanent"] = True

    return client


@pytest.fixture()
def saved_plan(app, user):
    with app.app_context():
        plan = Plan(
            user_id=user,
            city="Prayagraj",
            language="en",
            aqi_value=185,
            aqi_band="Poor",
            data_source="manual",
            used_fallback=True,
            summary="Reduce unnecessary outdoor exposure.",
            health_note="Seek medical advice for concerning symptoms.",
            household_data={},
            severe_symptoms_detected=False,
        )

        db.session.add(plan)
        db.session.flush()

        action = PlanAction(
            plan_id=plan.id,
            action_key="r1",
            category="routine",
            action="Avoid outdoor exercise during polluted hours.",
            why_it_matters="This reduces the amount of polluted air inhaled.",
            effort="easy",
            position=0,
            completed=False,
        )

        db.session.add(action)
        db.session.commit()

        return plan.id
