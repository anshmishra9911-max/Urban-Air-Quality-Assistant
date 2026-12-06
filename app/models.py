
from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import (
    CheckConstraint,
    Index,
    UniqueConstraint,
)


db = SQLAlchemy()


def utcnow():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    email = db.Column(
        db.String(254),
        unique=True,
        nullable=False,
        index=True
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    role = db.Column(
        db.String(20),
        nullable=False,
        default="user"
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow
    )

    plans = db.relationship(
        "Plan",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    __table_args__ = (
        CheckConstraint(
            "role IN ('user', 'admin')",
            name="ck_user_role"
        ),
    )


class AdminAccount(db.Model):
    __tablename__ = "admin_accounts"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    email = db.Column(
        db.String(254),
        unique=True,
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    totp_enabled = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    # Stores the last accepted TOTP time counter.
    # Prevents reuse of an accepted code.
    last_totp_counter = db.Column(
        db.BigInteger,
        nullable=False,
        default=-1
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow
    )


class Plan(db.Model):
    __tablename__ = "plans"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    city = db.Column(
        db.String(80),
        nullable=False
    )

    language = db.Column(
        db.String(2),
        nullable=False,
        default="en"
    )

    aqi_value = db.Column(
        db.Integer,
        nullable=True
    )

    aqi_band = db.Column(
        db.String(30),
        nullable=True
    )

    data_source = db.Column(
        db.String(30),
        nullable=False,
        default="rule_based"
    )

    used_fallback = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    summary = db.Column(
        db.Text,
        nullable=False,
        default=""
    )

    health_note = db.Column(
        db.Text,
        nullable=False,
        default=""
    )

    # Household-specific information is kept out of
    # administrator-facing aggregate queries.
    household_data = db.Column(
        db.JSON,
        nullable=False,
        default=dict
    )

    # Severe symptom detection is recorded separately
    # so the urgent-care warning never depends on AI output.
    severe_symptoms_detected = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        index=True
    )

    user = db.relationship(
        "User",
        back_populates="plans"
    )

    actions = db.relationship(
        "PlanAction",
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="PlanAction.position"
    )

    __table_args__ = (
        CheckConstraint(
            "aqi_value IS NULL OR "
            "(aqi_value >= 0 AND aqi_value <= 999)",
            name="ck_plan_aqi_range"
        ),
        CheckConstraint(
            "language IN ('en', 'hi')",
            name="ck_plan_language"
        ),
        Index(
            "ix_plans_created_band",
            "created_at",
            "aqi_band"
        ),
    )


class PlanAction(db.Model):
    __tablename__ = "plan_actions"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    plan_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "plans.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    action_key = db.Column(
        db.String(30),
        nullable=False
    )

    category = db.Column(
        db.String(30),
        nullable=False,
        default="routine"
    )

    action = db.Column(
        db.String(500),
        nullable=False
    )

    why_it_matters = db.Column(
        db.String(700),
        nullable=False
    )

    effort = db.Column(
        db.String(30),
        nullable=False,
        default="easy"
    )

    position = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    completed = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    plan = db.relationship(
        "Plan",
        back_populates="actions"
    )

    __table_args__ = (
        UniqueConstraint(
            "plan_id",
            "action_key",
            name="uq_plan_action_key"
        ),
        CheckConstraint(
            "category IN ("
            "'routine', 'indoor', 'sustainable'"
            ")",
            name="ck_action_category"
        ),
        CheckConstraint(
            "effort IN ('easy', 'medium', 'high')",
            name="ck_action_effort"
        ),
    )


class LoginAttempt(db.Model):
    __tablename__ = "login_attempts"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # HMAC-based identifiers rather than storing raw IPs
    # or raw email addresses in the lockout table.
    account_fingerprint = db.Column(
        db.String(64),
        nullable=False
    )

    ip_fingerprint = db.Column(
        db.String(64),
        nullable=False
    )

    failed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        index=True
    )

    __table_args__ = (
        Index(
            "ix_login_attempt_identity_time",
            "account_fingerprint",
            "ip_fingerprint",
            "failed_at"
        ),
    )


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    event_type = db.Column(
        db.String(50),
        nullable=False,
        index=True
    )

    actor_ref = db.Column(
        db.String(64),
        nullable=True
    )

    target_ref = db.Column(
        db.String(64),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        index=True
    )

    metadata_json = db.Column(
        db.JSON,
        nullable=False,
        default=dict
    )
