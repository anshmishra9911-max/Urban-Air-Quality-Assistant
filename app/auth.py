
import re
import time

import pyotp

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from sqlalchemy import select

from .models import (
    db,
    User,
    AdminAccount,
)

from .security import (
    hash_password,
    verify_password,
    password_needs_rehash,
    login_user,
    login_admin,
    logout_user,
    audit,
    is_login_locked,
    record_failed_login,
    clear_login_failures,
    current_user,
    current_admin,
)


auth_bp = Blueprint(
    "auth",
    __name__
)


def normalize_email(email):
    if not isinstance(email, str):
        return ""

    return email.strip().lower()


def valid_email(email):
    if not email or len(email) > 254:
        return False

    pattern = (
        r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
        r"@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
    )

    return bool(re.fullmatch(pattern, email))


def valid_password(password):
    return (
        isinstance(password, str)
        and 10 <= len(password) <= 1024
    )


def _record_user_failure(email):
    record_failed_login(email)

    audit(
        "login_failed"
    )

    db.session.commit()


def _record_admin_failure(email):
    record_failed_login(email)

    audit(
        "admin_login_failed"
    )

    db.session.commit()


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = normalize_email(
            request.form.get("email", "")
        )

        password = request.form.get(
            "password",
            ""
        )

        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        if not valid_email(email):
            flash(
                "Please enter a valid email address.",
                "error"
            )

            return render_template(
                "auth/register.html"
            ), 400

        if not valid_password(password):
            flash(
                "Your password must contain at least "
                "10 characters.",
                "error"
            )

            return render_template(
                "auth/register.html"
            ), 400

        if password != confirm_password:
            flash(
                "The passwords do not match.",
                "error"
            )

            return render_template(
                "auth/register.html"
            ), 400

        if is_login_locked(email):
            flash(
                "Too many attempts. Please try again "
                "after 15 minutes.",
                "error"
            )

            return render_template(
                "auth/register.html"
            ), 429

        existing = db.session.scalar(
            select(User).where(
                User.email == email
            )
        )

        if existing:
            # Generic response prevents account enumeration.
            flash(
                "Registration could not be completed. "
                "Please check your details or try logging in.",
                "error"
            )

            db.session.commit()

            return render_template(
                "auth/register.html"
            ), 400

        user = User(
            email=email,
            password_hash=hash_password(password),
            role="user",
            is_active=True
        )

        db.session.add(user)

        try:
            db.session.flush()

            audit(
                "user_registered",
                actor_id=user.id
            )

            db.session.commit()

        except Exception:
            db.session.rollback()

            flash(
                "We could not create your account. "
                "Please try again.",
                "error"
            )

            return render_template(
                "auth/register.html"
            ), 500

        login_user(user)

        return redirect(
            url_for("main.onboarding")
        )

    return render_template(
        "auth/register.html"
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(
            url_for("main.dashboard")
        )

    if request.method == "POST":
        email = normalize_email(
            request.form.get("email", "")
        )

        password = request.form.get(
            "password",
            ""
        )

        if not email or len(email) > 254:
            email = "invalid-account"

        if is_login_locked(email):
            return render_template(
                "auth/login.html",
                error=(
                    "Too many unsuccessful attempts. "
                    "Please wait 15 minutes before trying again."
                )
            ), 429

        user = db.session.scalar(
            select(User).where(
                User.email == email
            )
        )

        # Verify against a dummy Argon2 hash when the account
        # does not exist to reduce account-enumeration timing.
        if user is None:
            dummy_hash = current_app.config.get(
                "_DUMMY_PASSWORD_HASH"
            )

            if dummy_hash:
                verify_password(
                    dummy_hash,
                    password
                )

            _record_user_failure(email)

            return render_template(
                "auth/login.html",
                error="Invalid email or password."
            ), 401

        valid = verify_password(
            user.password_hash,
            password
        )

        if not valid or not user.is_active:
            _record_user_failure(email)

            return render_template(
                "auth/login.html",
                error="Invalid email or password."
            ), 401

        clear_login_failures(email)

        if password_needs_rehash(
            user.password_hash
        ):
            user.password_hash = hash_password(
                password
            )

        audit(
            "login_success",
            actor_id=user.id
        )

        db.session.commit()

        login_user(user)

        return redirect(
            url_for("main.dashboard")
        )

    return render_template(
        "auth/login.html"
    )


@auth_bp.route("/logout", methods=["POST"])
def logout():
    user = current_user()
    admin = current_admin()

    if user:
        audit(
            "logout",
            actor_id=user.id
        )

    elif admin:
        audit(
            "admin_logout"
        )

    db.session.commit()

    logout_user()

    flash(
        "You have been securely logged out.",
        "success"
    )

    return redirect(
        url_for("auth.login")
    )


def _matching_totp_counter(secret, code):
    """
    Validate TOTP using a one-step window and return
    the matching time counter.

    Checking the counter allows replay protection.
    """
    if (
        not isinstance(code, str)
        or not re.fullmatch(r"\d{6}", code)
    ):
        return None

    totp = pyotp.TOTP(secret)

    current_counter = totp.timecode(
        time.time()
    )

    for counter in (
        current_counter - 1,
        current_counter,
        current_counter + 1
    ):
        if counter < 0:
            continue

        expected = totp.at(
            counter * totp.interval
        )

        if expected == code:
            return counter

    return None


@auth_bp.route(
    "/admin/login",
    methods=["GET", "POST"]
)
def admin_login():
    if current_admin():
        return redirect(
            url_for("admin.dashboard")
        )

    if request.method == "POST":
        email = normalize_email(
            request.form.get("email", "")
        )

        password = request.form.get(
            "password",
            ""
        )

        totp_code = request.form.get(
            "totp_code",
            ""
        )

        if not email or len(email) > 254:
            email = "invalid-admin"

        if is_login_locked(email):
            return render_template(
                "auth/admin_login.html",
                error=(
                    "Too many unsuccessful attempts. "
                    "Please wait 15 minutes."
                )
            ), 429

        admin = db.session.scalar(
            select(AdminAccount).where(
                AdminAccount.email == email
            )
        )

        if admin is None:
            _record_admin_failure(email)

            return render_template(
                "auth/admin_login.html",
                error="Invalid administrator credentials."
            ), 401

        if (
            not admin.is_active
            or not verify_password(
                admin.password_hash,
                password
            )
        ):
            _record_admin_failure(email)

            return render_template(
                "auth/admin_login.html",
                error="Invalid administrator credentials."
            ), 401

        if current_app.config["ADMIN_TOTP_REQUIRED"]:
            secret = current_app.config[
                "ADMIN_TOTP_SECRET"
            ]

            matching_counter = _matching_totp_counter(
                secret,
                totp_code
            )

            if (
                matching_counter is None
                or matching_counter <= admin.last_totp_counter
            ):
                _record_admin_failure(email)

                return render_template(
                    "auth/admin_login.html",
                    error="Invalid administrator credentials."
                ), 401

            # Commit the counter before creating the session.
            # Concurrent reuse of a code is rejected.
            admin.last_totp_counter = matching_counter

        clear_login_failures(email)

        audit(
            "admin_login_success"
        )

        db.session.commit()

        login_admin(admin)

        return redirect(
            url_for("admin.dashboard")
        )

    return render_template(
        "auth/admin_login.html"
    )


def seed_admin():
    """
    Seed the administrator from environment configuration.

    Existing accounts are not silently overwritten.
    """
    email = current_app.config.get(
        "ADMIN_EMAIL"
    )

    password = current_app.config.get(
        "ADMIN_PASSWORD"
    )

    if not email or not password:
        return

    email = normalize_email(email)

    existing = db.session.scalar(
        select(AdminAccount).where(
            AdminAccount.email == email
        )
    )

    if existing:
        return

    admin = AdminAccount(
        email=email,
        password_hash=hash_password(password),
        totp_enabled=current_app.config[
            "ADMIN_TOTP_REQUIRED"
        ]
    )

    db.session.add(admin)
    db.session.commit()
