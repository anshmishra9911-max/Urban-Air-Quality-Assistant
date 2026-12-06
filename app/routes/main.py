
import re
import unicodedata

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
    abort,
)

from sqlalchemy import select, desc

from ..models import db, Plan, PlanAction
from ..security import login_required
from ..aqi import lookup_aqi, validate_manual_aqi
from ..ai import generate_plan
from ..i18n import get_language


main_bp = Blueprint("main", __name__)


ALLOWED_CITIES = {
    "Prayagraj",
    "Delhi",
    "Lucknow",
    "Mumbai"
}

ALLOWED_COMMUTES = {
    "walking",
    "cycling",
    "public_transport",
    "two_wheeler",
    "car",
    "mixed"
}

ALLOWED_FUELS = {
    "lpg",
    "electric",
    "induction",
    "wood",
    "coal",
    "dung",
    "other"
}

ALLOWED_HEATING = {
    "none",
    "electric",
    "gas",
    "wood",
    "coal",
    "other"
}

ALLOWED_HOME_TYPES = {
    "apartment",
    "independent_house",
    "shared",
    "other"
}


SEVERE_SYMPTOMS = [
    r"\bchest pain\b",
    r"\bsevere breathlessness\b",
    r"\bsevere shortness of breath\b",
    r"\bcan't breathe\b",
    r"\bcannot breathe\b",
    r"\bstruggling to breathe\b",
    r"\bblue lips\b",
    r"\bbluish lips\b",
    r"\bfainting\b",
    r"\bunconscious\b",
    r"\bpassed out\b",
    r"\bsevere wheezing\b",
    r"\bnot able to breathe\b",
    r"\bsaans nahi aa rahi\b",
    r"\bsaans lene mein dikkat\b",
    r"\bsaans lene mein takleef\b",
    r"\bsaans phool rahi\b",
    r"\bseene mein dard\b",
    r"\bchhati mein dard\b",
    r"\bbehosh\b",
    r"\bhonth neele\b",
    r"\bhonth neela padna\b",
    r"\bनीले होंठ\b",
    r"\bहोंठ नीले\b",
    r"\bसीने में दर्द\b",
    r"\bछाती में दर्द\b",
    r"\bसाँस नहीं आ रही\b",
    r"\bसांस नहीं आ रही\b",
    r"\bसांस लेने में तकलीफ\b",
    r"\bसाँस लेने में तकलीफ़\b",
    r"\bबेहोश\b",
    r"\bबेहोशी\b",
    r"\bदम घुट रहा\b",
    r"\bसांस फूल रही\b"
]


def detect_severe_symptoms(note):
    if not isinstance(note, str):
        return False

    normalized = unicodedata.normalize(
        "NFKC",
        note
    ).lower()

    return any(
        re.search(pattern, normalized, re.IGNORECASE)
        for pattern in SEVERE_SYMPTOMS
    )


def _parse_checkbox(form, name):
    return form.get(name) in {"on", "true", "1", "yes"}


def _validate_choice(value, allowed, field_name):
    if value not in allowed:
        raise ValueError(
            f"Please select a valid {field_name}."
        )

    return value


@main_bp.route("/dashboard")
@login_required
def dashboard():
    user = main_user = __import__(
        "flask"
    ).g.current_user

    latest_plan = db.session.scalar(
        select(Plan)
        .where(Plan.user_id == user.id)
        .order_by(desc(Plan.created_at))
        .limit(1)
    )

    return render_template(
        "main/dashboard.html",
        latest_plan=latest_plan,
        user=user
    )


@main_bp.route(
    "/onboarding",
    methods=["GET", "POST"]
)
@login_required
def onboarding():
    user = __import__("flask").g.current_user

    if request.method == "GET":
        return render_template(
            "main/onboarding.html",
            default_city=current_app.config["DEFAULT_CITY"]
        )

    form = request.form

    try:
        city = form.get("city", "").strip()

        if city not in ALLOWED_CITIES:
            raise ValueError("Please select a supported city.")

        manual_aqi = validate_manual_aqi(
            form.get("manual_aqi")
        )

        household = {
            "children": _parse_checkbox(form, "children"),
            "elderly": _parse_checkbox(form, "elderly"),
            "respiratory_sensitivity": _parse_checkbox(
                form,
                "respiratory_sensitivity"
            ),
            "has_purifier": _parse_checkbox(
                form,
                "has_purifier"
            )
        }

        commute = _validate_choice(
            form.get("commute", "mixed"),
            ALLOWED_COMMUTES,
            "commute option"
        )

        cooking_fuel = _validate_choice(
            form.get("cooking_fuel", "lpg"),
            ALLOWED_FUELS,
            "cooking fuel"
        )

        heating = _validate_choice(
            form.get("heating", "none"),
            ALLOWED_HEATING,
            "heating option"
        )

        home_type = _validate_choice(
            form.get("home_type", "apartment"),
            ALLOWED_HOME_TYPES,
            "home type"
        )

        free_note = form.get(
            "free_note",
            ""
        )

        if not isinstance(free_note, str) or len(free_note) > 500:
            raise ValueError(
                "Your optional note must be 500 characters or fewer."
            )

    except ValueError as exc:
        flash(str(exc), "error")

        return render_template(
            "main/onboarding.html",
            default_city=current_app.config["DEFAULT_CITY"]
        ), 400

    language = get_language()

    aqi = lookup_aqi(
        city=city,
        token=current_app.config.get("WAQI_API_TOKEN"),
        manual_aqi=manual_aqi,
        language=language,
        timeout=5
    )

    severe = detect_severe_symptoms(free_note)

    plan_output, used_fallback = generate_plan(
        api_key=current_app.config.get("GEMINI_API_KEY"),
        model=current_app.config.get("GEMINI_MODEL"),
        city=city,
        aqi_value=aqi.value,
        aqi_band=aqi.band,
        household=household,
        commute=commute,
        cooking_fuel=cooking_fuel,
        heating=heating,
        home_type=home_type,
        free_note=free_note,
        language=language
    )

    # Never store the free note. Store only the emergency
    # detection result and household settings needed for
    # the saved plan.
    plan = Plan(
        user_id=user.id,
        city=city,
        language=language,
        aqi_value=aqi.value,
        aqi_band=aqi.band,
        data_source=aqi.source,
        used_fallback=used_fallback,
        summary=plan_output.summary,
        health_note=plan_output.health_note,
        household_data=household,
        severe_symptoms_detected=severe
    )

    db.session.add(plan)
    db.session.flush()

    groups = [
        ("routine", plan_output.daily_routine),
        ("indoor", plan_output.indoor_hacks),
        ("sustainable", plan_output.sustainable_alternatives)
    ]

    position = 0

    for category, items in groups:
        for item in items:
            db.session.add(
                PlanAction(
                    plan_id=plan.id,
                    action_key=item.id,
                    category=category,
                    action=item.action,
                    why_it_matters=item.why_it_matters,
                    effort=item.effort,
                    position=position
                )
            )

            position += 1

    db.session.commit()

    session["latest_aqi_message"] = aqi.message
    session["latest_aqi_source"] = aqi.source

    return redirect(
        url_for(
            "plans.detail",
            plan_id=plan.id
        )
    )

@main_bp.route("/privacy")
def privacy():
    return render_template("privacy.html")
