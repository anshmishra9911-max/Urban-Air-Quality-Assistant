
from flask import Blueprint, redirect, request, session, url_for


lang_bp = Blueprint("lang", __name__)


@lang_bp.route("/lang/<language>", methods=["GET"])
def switch_language(language):
    if language not in {"en", "hi"}:
        return redirect(
            request.referrer or url_for("auth.login")
        )

    session["language"] = language

    destination = request.referrer

    if not destination:
        if session.get("user_id"):
            return redirect(url_for("main.dashboard"))

        return redirect(url_for("auth.login"))

    # Accept only relative application paths.
    from urllib.parse import urlsplit

    parsed = urlsplit(destination)

    if parsed.scheme or parsed.netloc:
        return redirect(url_for("auth.login"))

    if not destination.startswith("/") or destination.startswith("//"):
        return redirect(url_for("auth.login"))

    return redirect(destination)
