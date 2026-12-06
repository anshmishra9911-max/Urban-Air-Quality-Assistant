
from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    request,
    url_for,
    g,
)

from sqlalchemy import select, desc

from ..models import db, Plan, PlanAction
from ..security import login_required


plans_bp = Blueprint("plans", __name__)


def owned_plan_or_404(plan_id, user_id):
    plan = db.session.scalar(
        select(Plan).where(
            Plan.id == plan_id,
            Plan.user_id == user_id
        )
    )

    if plan is None:
        abort(404)

    return plan


@plans_bp.route("/plans")
@login_required
def list_plans():
    user = g.current_user

    plans = db.session.scalars(
        select(Plan)
        .where(Plan.user_id == user.id)
        .order_by(desc(Plan.created_at))
        .limit(100)
    ).all()

    return __import__(
        "flask"
    ).render_template(
        "plans/list.html",
        plans=plans
    )


@plans_bp.route("/plans/<int:plan_id>")
@login_required
def detail(plan_id):
    user = g.current_user

    plan = owned_plan_or_404(
        plan_id,
        user.id
    )

    return __import__(
        "flask"
    ).render_template(
        "plans/detail.html",
        plan=plan,
        urgent_alert=plan.severe_symptoms_detected,
        aqi_message=__import__(
            "flask"
        ).session.get("latest_aqi_message")
    )


@plans_bp.route(
    "/plans/<int:plan_id>/toggle-action",
    methods=["POST"]
)
@login_required
def toggle_action(plan_id):
    user = g.current_user

    plan = owned_plan_or_404(
        plan_id,
        user.id
    )

    action_id = request.form.get("action_id", "")

    try:
        action_id = int(action_id)
    except (ValueError, TypeError):
        abort(404)

    action = db.session.scalar(
        select(PlanAction).where(
            PlanAction.id == action_id,
            PlanAction.plan_id == plan.id
        )
    )

    if action is None:
        abort(404)

    action.completed = not action.completed

    db.session.commit()

    return redirect(
        url_for(
            "plans.detail",
            plan_id=plan.id
        )
    )
