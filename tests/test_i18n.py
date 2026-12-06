
def test_hindi_language_switch(client):
    response = client.get(
        "/lang/hi",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert session.get("language") == "hi"


def test_english_language_switch(client):
    client.get("/lang/hi")

    response = client.get(
        "/lang/en",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert session.get("language") == "en"


def test_invalid_language_is_rejected(client):
    response = client.get("/lang/fr")

    assert response.status_code in (302, 400, 404)


def test_hindi_translation_is_available():
    from app.i18n import TRANSLATIONS

    assert "hi" in TRANSLATIONS
    assert "en" in TRANSLATIONS
    assert TRANSLATIONS["hi"]
    assert TRANSLATIONS["en"]


def test_hindi_dictionary_has_important_strings():
    from app.i18n import TRANSLATIONS

    required = [
        "app_name",
        "aqi",
        "plans",
        "health_note",
        "urgent_title",
        "urgent_message",
        "privacy",
    ]

    for key in required:
        assert key in TRANSLATIONS["hi"]
        assert TRANSLATIONS["hi"][key]


def test_severe_symptom_terms_english():
    from app.ai import detect_severe_symptoms

    symptoms = [
        "I have chest pain.",
        "Severe breathlessness",
        "I feel faint.",
        "My lips are turning blue.",
    ]

    for symptom in symptoms:
        assert detect_severe_symptoms(symptom) is True


def test_severe_symptom_terms_hindi():
    from app.ai import detect_severe_symptoms

    symptoms = [
        "सीने में तेज दर्द",
        "सांस लेने में बहुत परेशानी",
        "मैं बेहोश हो रहा हूँ",
        "होंठ नीले पड़ रहे हैं",
    ]

    for symptom in symptoms:
        assert detect_severe_symptoms(symptom) is True


def test_normal_note_does_not_trigger_emergency():
    from app.ai import detect_severe_symptoms

    assert detect_severe_symptoms(
        "I would like cleaner air at home."
    ) is False
