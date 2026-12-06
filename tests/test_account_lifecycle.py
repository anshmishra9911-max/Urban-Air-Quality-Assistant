
from app import db
from app.models import AuditLog, Plan, User


def test_account_deletion_requires_password(
    app,
    authenticated_client,
    user,
    saved_plan,
):
    response = authenticated_client.post(
        "/account/delete",
        data={"password": "WrongPassword!123"},
        follow_redirects=False,
    )

    assert response.status_code in (200, 302, 400, 403)

    with app.app_context():
        assert db.session.get(User, user) is not None


def test_account_deletion_removes_plans_and_records_audit(
    app,
    authenticated_client,
    user,
    saved_plan,
):
    response = authenticated_client.post(
        "/account/delete",
        data={"password": "FamilyPassword!123"},
        follow_redirects=False,
    )

    assert response.status_code in (200, 302)

    with app.app_context():
        assert db.session.get(User, user) is None
        assert db.session.get(Plan, saved_plan) is None

        audit = AuditLog.query.filter_by(
            event_type="account_deleted"
        ).first()

        assert audit is not None

        assert "family@example.test" not in str(
            audit.metadata_json
        )
        assert "family@example.test" not in str(
            audit.actor_ref
        )
    