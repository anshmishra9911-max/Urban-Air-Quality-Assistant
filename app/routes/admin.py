
from datetime import datetime, timedelta, timezone

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    url_for,
    g,
    request,
    render_template,
)

from sqlalchemy import select, func, desc, case

from ..models import db, User, Plan, AuditLog
from ..security import (
    admin_required,
    audit,
    opaque_user_reference
)


admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/admin"
)


@admin_bp.route("/")
@admin_required
def dashboard():
    total_users = db.session.scalar(
        select(func.count(User.id))
    ) or 0

    total_plans = db.session.scalar(
        select(func.count(Plan.id))
    ) or 0

    fallback_count = db.session.scalar(
        select(func.count(Plan.id)).where(
            Plan.used_fallback.is_(True)
        )
    ) or 0

    fallback_rate = (
        round(
            (fallback_count / total_plans) * 100,
            1
        )
        if total_plans
        else 0
    )

    aqi_distribution = db.session.execute(
        select(
            Plan.aqi_band,
            func.count(Plan.id)
        )
        .where(Plan.aqi_band.is_not(None))
        .group_by(Plan.aqi_band)
    ).all()

    since = datetime.now(timezone.utc) - timedelta(days=30)

    plans_per_day = db.session.execute(
        select(
            func.date(Plan.created_at),
            func.count(Plan.id)
        )
        .where(Plan.created_at >= since)
        .group_by(func.date(Plan.created_at))
        .order_by(func.date(Plan.created_at))
    ).all()

    # No household_data, notes or symptom fields are selected.
    users = db.session.execute(
        select(
            User.id,
            User.email,
            User.is_active,
            User.created_at
        )
        .order_by(desc(User.created_at))
        .limit(100)
    ).all()

    audit_logs = db.session.scalars(
        select(AuditLog)
        .order_by(desc(AuditLog.created_at))
        .limit(100)
    ).all()

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_plans=total_plans,
        fallback_rate=fallback_rate,
        aqi_distribution=aqi_distribution,
        plans_per_day=plans_per_day,
        users=users,
        audit_logs=audit_logs
    )


@admin_bp.route(
    "/users/<int:user_id>/toggle",
    methods=["POST"]
)
@admin_required
def toggle_user(user_id):
    user = db.session.get(
        User,
        user_id
    )

    if user is None:
        abort(404)

    if user.role == "admin":
        abort(403)

    user.is_active = not user.is_active

    audit(
        "user_disabled" if not user.is_active else "user_enabled",
        target_id=user.id
    )

    db.session.commit()

    flash(
        "User account status updated.",
        "success"
    )

    return redirect(
        url_for("admin.dashboard")
    )
