
from unittest.mock import Mock, patch

from app.aqi import lookup_aqi, classify_aqi


def test_classify_indian_aqi_bands():
    assert classify_aqi(25) == "Good"
    assert classify_aqi(75) == "Satisfactory"
    assert classify_aqi(150) == "Moderate"
    assert classify_aqi(250) == "Poor"
    assert classify_aqi(350) == "Very Poor"
    assert classify_aqi(450) == "Severe"


def test_manual_aqi_when_waqi_fails():
    with patch("app.aqi.requests.get", side_effect=TimeoutError):
        result = lookup_aqi(
            "Prayagraj",
            "test-token",
            manual_aqi=175,
        )

    assert result.value == 175
    assert result.source == "manual"


def test_no_manual_reading_uses_rule_based_fallback():
    with patch(
        "app.aqi.requests.get",
        side_effect=TimeoutError,
    ):
        result = lookup_aqi(
            "Prayagraj",
            "test-token",
            manual_aqi=None,
        )

    assert result.value is None
    assert result.source == "unavailable"
    assert result.live_available is False


def test_waqi_success():
    response = Mock()
    response.status_code = 200
    response.json.return_value = {
        "status": "ok",
        "data": {"aqi": 125},
    }
    response.raise_for_status.return_value = None

    with patch("app.aqi.requests.get", return_value=response):
        result = lookup_aqi("Prayagraj", "test-token")

    assert result.value == 125
    assert result.source == "waqi"


def test_waqi_dash_value_uses_manual_fallback():
    response = Mock()
    response.status_code = 200
    response.json.return_value = {
        "status": "ok",
        "data": {"aqi": "-"},
    }
    response.raise_for_status.return_value = None

    with patch("app.aqi.requests.get", return_value=response):
        result = lookup_aqi(
            "Prayagraj",
            "test-token",
            manual_aqi=220,
        )

    assert result.value == 220
    assert result.source == "manual"


def test_waqi_invalid_json_uses_manual_fallback():
    response = Mock()
    response.status_code = 200
    response.json.side_effect = ValueError("Invalid JSON")
    response.raise_for_status.return_value = None

    with patch("app.aqi.requests.get", return_value=response):
        result = lookup_aqi(
            "Prayagraj",
            "test-token",
            manual_aqi=100,
        )

    assert result.value == 100
    assert result.source == "manual"


def test_waqi_http_error_uses_manual_fallback():
    response = Mock()
    response.raise_for_status.side_effect = (
        Exception("HTTP error")
    )

    with patch("app.aqi.requests.get", return_value=response):
        result = lookup_aqi(
            "Prayagraj",
            "test-token",
            manual_aqi=90,
        )

    assert result.value == 90
    assert result.source == "manual"


def test_waqi_timeout_is_five_seconds():
    response = Mock()
    response.json.return_value = {
        "status": "ok",
        "data": {"aqi": 100},
    }
    response.raise_for_status.return_value = None

    with patch("app.aqi.requests.get", return_value=response) as mocked:
        lookup_aqi("Prayagraj", "test-token")

    assert mocked.call_args.kwargs["timeout"] == 5
