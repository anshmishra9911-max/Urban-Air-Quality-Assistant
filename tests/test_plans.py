
from app import db
from app.models import Plan, PlanAction, User
from app.security import hash_password


def test_plan_requires_authentication(client):
    response = client.get("/plans")

    assert response.status_code in (302, 401)


def test_plan_ownership_returns_404(
    app,
    authenticated_client,
    saved_plan,
):
    with app.app_context():
        other = User(
            email="another@example.test",
            password_hash=hash_password("AnotherPassword!123"),
            is_active=True,
        )
        db.session.add(other)
        db.session.commit()

        plan = Plan(
            user_id=other.id,
            city="Delhi",
            language="en",
            aqi_value=300,
            aqi_band="Poor",
            data_source="manual",
            used_fallback=True,
            summary="Private plan.",
            health_note="Private note.",
            household_data={},
            severe_symptoms_detected=False,
        )

        db.session.add(plan)
        db.session.commit()
        other_plan_id = plan.id

    response = authenticated_client.get(
        f"/plans/{other_plan_id}"
    )

    assert response.status_code == 404


def test_checklist_action_persists(
    app,
    authenticated_client,
    saved_plan,
):
    response = authenticated_client.post(
        f"/plans/{saved_plan}/toggle-action",
        data={"action_id": "r1"},
        follow_redirects=False,
    )

    assert response.status_code in (302, 303)

    with app.app_context():
        action = PlanAction.query.filter_by(
            plan_id=saved_plan,
            action_key="r1",
        ).first()

        assert action is not None
        assert action.completed is True


def test_checklist_can_be_toggled_back(
    app,
    authenticated_client,
    saved_plan,
):
    for _ in range(2):
        authenticated_client.post(
            f"/plans/{saved_plan}/toggle-action",
            data={"action_id": "r1"},
        )

    with app.app_context():
        action = PlanAction.query.filter_by(
            plan_id=saved_plan,
            action_key="r1",
        ).first()

        assert action.completed is False


def test_another_user_cannot_toggle_action(
    app,
    authenticated_client,
    saved_plan,
):
    with app.app_context():
        other = User(
            email="other@example.test",
            password_hash=hash_password("AnotherPassword!123"),
            is_active=True,
        )
        db.session.add(other)
        db.session.commit()

        plan = Plan(
            user_id=other.id,
            city="Delhi",
            language="en",
            aqi_value=250,
            aqi_band="Poor",
            data_source="manual",
            used_fallback=True,
            summary="Another plan.",
            health_note="General guidance.",
            household_data={},
            severe_symptoms_detected=False,
        )
        db.session.add(plan)
        db.session.flush()

        action = PlanAction(
            plan_id=plan.id,
            action_key="r1",
            category="routine",
            action="Private action.",
            why_it_matters="Private explanation.",
            effort="easy",
            position=0,
            completed=False,
        )
        db.session.add(action)
        db.session.commit()

        other_plan_id = plan.id

    response = authenticated_client.post(
        f"/plans/{other_plan_id}/toggle-action",
        data={"action_id": "r1"},
    )

    assert response.status_code == 404
