
import requests

from urllib.parse import quote
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class AQIResult:
    city: str
    value: Optional[int]
    band: Optional[str]
    source: str
    live_available: bool
    message: str
    guidance: str


AQI_BANDS = [
    (50, "Good"),
    (100, "Satisfactory"),
    (200, "Moderate"),
    (300, "Poor"),
    (400, "Very Poor"),
    (float("inf"), "Severe"),
]


AQI_GUIDANCE = {
    "Good": {
        "en": "Air quality is good. Normal outdoor activities are generally suitable.",
        "hi": "हवा की गुणवत्ता अच्छी है। सामान्य बाहरी गतिविधियाँ की जा सकती हैं।"
    },
    "Satisfactory": {
        "en": "Most people can continue normal activities. Sensitive individuals should monitor symptoms.",
        "hi": "अधिकांश लोग सामान्य गतिविधियाँ कर सकते हैं। संवेदनशील लोग अपने लक्षणों पर ध्यान दें।"
    },
    "Moderate": {
        "en": "People with asthma or respiratory sensitivity should reduce prolonged outdoor exertion.",
        "hi": "अस्थमा या साँस संबंधी संवेदनशीलता वाले लोग लंबे समय तक बाहर मेहनत करने से बचें।"
    },
    "Poor": {
        "en": "Reduce outdoor exertion. Children, older adults and sensitive individuals should limit exposure.",
        "hi": "बाहर शारीरिक मेहनत कम करें। बच्चों, बुज़ुर्गों और संवेदनशील लोगों का बाहर रहना सीमित रखें।"
    },
    "Very Poor": {
        "en": "Avoid prolonged outdoor activities. Keep indoor air cleaner and use a well-fitted mask when exposure is unavoidable.",
        "hi": "लंबे समय तक बाहर न रहें। घर की हवा साफ रखने का प्रयास करें और बाहर जाना ज़रूरी हो तो अच्छी फिटिंग वाला मास्क पहनें।"
    },
    "Severe": {
        "en": "Avoid outdoor exertion. Keep windows closed during pollution peaks and seek medical advice if symptoms develop.",
        "hi": "बाहर मेहनत वाला काम न करें। प्रदूषण अधिक होने पर खिड़कियाँ बंद रखें और लक्षण होने पर चिकित्सकीय सलाह लें।"
    }
}


def classify_aqi(value: int) -> str:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("AQI must be an integer.")

    if not 0 <= value <= 999:
        raise ValueError("AQI must be between 0 and 999.")

    for upper_limit, band in AQI_BANDS:
        if value <= upper_limit:
            return band

    return "Severe"


def validate_manual_aqi(value) -> Optional[int]:
    if value is None or value == "":
        return None

    if isinstance(value, bool):
        raise ValueError("Invalid manual AQI.")

    try:
        number = int(value)
    except (ValueError, TypeError):
        raise ValueError("AQI must be a whole number.")

    if not 0 <= number <= 999:
        raise ValueError("AQI must be between 0 and 999.")

    return number


def get_aqi_guidance(value, language="en"):
    if value is None:
        return (
            "Live air-quality data is unavailable. "
            "Use local pollution precautions and check again later."
            if language == "en"
            else
            "हवा की गुणवत्ता का लाइव डेटा उपलब्ध नहीं है। "
            "सावधानी बरतें और कुछ समय बाद दोबारा जाँच करें।"
        )

    band = classify_aqi(value)

    return AQI_GUIDANCE[band].get(
        language,
        AQI_GUIDANCE[band]["en"]
    )


def _parse_waqi_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("Invalid WAQI response.")

    if payload.get("status") != "ok":
        raise ValueError("WAQI did not return a successful status.")

    data = payload.get("data")

    if not isinstance(data, dict):
        raise ValueError("Missing WAQI data.")

    raw_aqi = data.get("aqi")

    if raw_aqi is None or raw_aqi == "-":
        raise ValueError("AQI reading is unavailable.")

    try:
        value = int(raw_aqi)
    except (ValueError, TypeError):
        raise ValueError("WAQI returned an invalid AQI.")

    if not 0 <= value <= 999:
        raise ValueError("WAQI AQI is outside the supported range.")

    return value


def lookup_aqi(
    city,
    token,
    manual_aqi=None,
    language="en",
    timeout=5
):
    manual_aqi = validate_manual_aqi(manual_aqi)

    if not isinstance(city, str) or not city.strip():
        raise ValueError("A valid city is required.")

    city = city.strip()

    if not token:
        return _fallback_result(
            city,
            manual_aqi,
            language,
            "WAQI token is not configured."
        )

    try:
        url = (
            "https://api.waqi.info/feed/"
            + quote(city, safe="")
            + "/"
        )

        response = requests.get(
            url,
            params={"token": token},
            timeout=timeout,
            headers={
                "Accept": "application/json",
                "User-Agent": "UrbanAirQualityAssistant/1.0"
            }
        )

        response.raise_for_status()

        try:
            payload = response.json()
        except ValueError as exc:
            raise ValueError("WAQI returned invalid JSON.") from exc

        value = _parse_waqi_payload(payload)

        return AQIResult(
            city=city,
            value=value,
            band=classify_aqi(value),
            source="waqi",
            live_available=True,
            message="Live AQI data retrieved successfully.",
            guidance=get_aqi_guidance(value, language)
        )

    except (
        requests.RequestException,
        ValueError,
        TypeError,
    ):
        return _fallback_result(
            city,
            manual_aqi,
            language,
            "Live AQI data is temporarily unavailable."
        )


def _fallback_result(
    city,
    manual_aqi,
    language,
    failure_message
):
    if manual_aqi is not None:
        value = manual_aqi

        return AQIResult(
            city=city,
            value=value,
            band=classify_aqi(value),
            source="manual",
            live_available=False,
            message=(
                failure_message
                + " Using your manually entered AQI."
            ),
            guidance=get_aqi_guidance(value, language)
        )

    return AQIResult(
        city=city,
        value=None,
        band=None,
        source="unavailable",
        live_available=False,
        message=(
            failure_message
            + " No manual reading was provided. "
            "Recommendations will use precautionary guidance."
        ),
        guidance=get_aqi_guidance(None, language)
    )
