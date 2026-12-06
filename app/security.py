
import hashlib
import hmac
import secrets
import time
import uuid

from datetime import datetime, timedelta, timezone
from functools import wraps

from argon2 import PasswordHasher
from argon2.exceptions import (
    VerifyMismatchError,
    VerificationError,
    InvalidHashError,
)

from flask import (
    abort,
    current_app,
    g,
    jsonify,
    redirect,
    request,
    session,
    url_for,
)

from sqlalchemy import and_, or_, func

from .models import (
    db,
    User,
    AdminAccount,
    LoginAttempt,
    AuditLog,
)


_password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16
)


def hash_password(password: str) -> str:
    if not isinstance(password, str):
        raise ValueError("Invalid password.")

    if len(password) < 10:
        raise ValueError(
            "Password must contain at least 10 characters."
        )

    if len(password) > 1024:
        raise ValueError("Password is too long.")

    return _password_hasher.hash(password)


def verify_password(stored_hash: str, password: str) -> bool:
    if not isinstance(password, str):
        return False

    if not isinstance(stored_hash, str):
        return False

    try:
        return _password_hasher.verify(
            stored_hash,
            password
        )

    except (
        VerifyMismatchError,
        VerificationError,
        InvalidHashError,
        ValueError,
    ):
        return False


def password_needs_rehash(stored_hash: str) -> bool:
    try:
        return _password_hasher.check_needs_rehash(
            stored_hash
        )
    except (VerificationError, InvalidHashError, ValueError):
        return True


def fingerprint(value: str) -> str:
    """
    Create an HMAC fingerprint for identifiers used in
    lockout and audit operations.

    The secret is never exposed in stored fingerprints.
    """
    key = current_app.config["SECRET_KEY"].encode()

    return hmac.new(
        key,
        value.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()


def opaque_user_reference(user_id: int) -> str:
    return fingerprint(f"user:{user_id}")


def audit(
    event_type: str,
    actor_id=None,
    target_id=None,
    metadata=None
):
    """
    Audit events must never include passwords, TOTP codes,
    email addresses, free notes or health information.
    """
    forbidden = {
        "email",
        "password",
        "password_hash",
        "totp",
        "totp_secret",
        "free_note",
        "health",
        "health_flags",
        "symptoms",
        "name",
        "address",
        "ip",
    }

    safe_metadata = {}

    for key, value in (metadata or {}).items():
        if str(key).lower() in forbidden:
            continue

        if isinstance(value, (str, int, float, bool)):
            safe_metadata[str(key)[:50]] = value

    record = AuditLog(
        event_type=event_type[:50],
        actor_ref=(
            opaque_user_reference(actor_id)
            if actor_id is not None
            else None
        ),
        target_ref=(
            opaque_user_reference(target_id)
            if target_id is not None
            else None
        ),
        metadata_json=safe_metadata
    )

    db.session.add(record)
    db.session.flush()

    return record


def get_client_ip():
    """
    request.remote_addr is used after the configured
    ProxyFix middleware has processed trusted proxy headers.
    """
    return request.remote_addr or "unknown"


def _identity_fingerprints(identifier: str):
    account = fingerprint(
        identifier.strip().lower()[:254]
    )

    ip = fingerprint(get_client_ip())

    return account, ip


def is_login_locked(identifier: str) -> bool:
    account_fp, ip_fp = _identity_fingerprints(
        identifier
    )

    cutoff = datetime.now(timezone.utc) - timedelta(
        seconds=current_app.config[
            "LOGIN_LOCKOUT_SECONDS"
        ]
    )

    failures = db.session.query(
        func.count(LoginAttempt.id)
    ).filter(
        LoginAttempt.failed_at >= cutoff,
        or_(
            and_(
                LoginAttempt.account_fingerprint == account_fp,
                LoginAttempt.ip_fingerprint == ip_fp
            ),
            LoginAttempt.ip_fingerprint == ip_fp
        )
    ).scalar()

    return failures >= current_app.config[
        "LOGIN_MAX_FAILURES"
    ]


def record_failed_login(identifier: str):
    account_fp, ip_fp = _identity_fingerprints(
        identifier
    )

    db.session.add(
        LoginAttempt(
            account_fingerprint=account_fp,
            ip_fingerprint=ip_fp
        )
    )

    db.session.flush()


def clear_login_failures(identifier: str):
    account_fp, ip_fp = _identity_fingerprints(
        identifier
    )

    db.session.query(LoginAttempt).filter(
        or_(
            LoginAttempt.account_fingerprint == account_fp,
            LoginAttempt.ip_fingerprint == ip_fp
        )
    ).delete(synchronize_session=False)


def regenerate_session():
    """
    Rotate the Flask session identifier after authentication.

    Flask's default cookie-backed sessions do not expose a
    server-side session ID. Clearing and rebuilding the
    session prevents reuse of pre-authentication state.
    """
    previous_language = session.get("language", "en")

    session.clear()

    session.permanent = True
    session["language"] = previous_language
    session["authenticated_at"] = int(time.time())
    session["last_activity"] = int(time.time())

    session.modified = True


def login_user(user: User):
    regenerate_session()

    session["user_id"] = user.id
    session["role"] = user.role


def login_admin(admin: AdminAccount):
    regenerate_session()

    session["admin_id"] = admin.id
    session["role"] = "admin"


def logout_user():
    session.clear()


def current_user():
    user_id = session.get("user_id")

    if not user_id:
        return None

    user = db.session.get(User, user_id)

    if not user or not user.is_active:
        session.clear()
        return None

    return user


def current_admin():
    admin_id = session.get("admin_id")

    if not admin_id:
        return None

    admin = db.session.get(
        AdminAccount,
        admin_id
    )

    if not admin or not admin.is_active:
        session.clear()
        return None

    return admin


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = current_user()

        if not user:
            return redirect(url_for("auth.login"))

        g.current_user = user

        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        admin = current_admin()

        if not admin:
            return redirect(
                url_for("auth.admin_login")
            )

        g.current_admin = admin

        return view(*args, **kwargs)

    return wrapped


def initialize_session_security(app):
    @app.before_request
    def enforce_idle_timeout():
        if not session.get("user_id") and not session.get(
            "admin_id"
        ):
            return None

        now = int(time.time())

        last_activity = session.get(
            "last_activity",
            now
        )

        timeout = int(
            app.config[
                "PERMANENT_SESSION_LIFETIME_SECONDS"
            ]
        )

        if now - last_activity > timeout:
            session.clear()

            if request.path.startswith("/admin"):
                return redirect(
                    url_for("auth.admin_login")
                )

            return redirect(
                url_for("auth.login")
            )

        session["last_activity"] = now

        return None


def initialize_security_headers(app):
    @app.before_request
    def assign_request_id():
        supplied_id = request.headers.get(
            "X-Request-ID",
            ""
        )

        # Only accept short, safe request IDs from clients.
        if (
            supplied_id
            and len(supplied_id) <= 64
            and supplied_id.isascii()
            and supplied_id.replace("-", "").isalnum()
        ):
            g.request_id = supplied_id
        else:
            g.request_id = str(uuid.uuid4())

    @app.after_request
    def apply_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"

        response.headers["Referrer-Policy"] = (
            "strict-origin-when-cross-origin"
        )

        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), "
            "payment=(), usb=()"
        )

        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data:; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none'"
        )

        response.headers["X-Request-ID"] = (
            getattr(g, "request_id", str(uuid.uuid4()))
        )

        if request.is_secure:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )

        return response
