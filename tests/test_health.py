
def test_healthz_returns_ok(client):
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_healthz_has_security_headers(client):
    response = client.get("/healthz")

    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert response.headers.get("Referrer-Policy") == (
        "strict-origin-when-cross-origin"
    )
    assert response.headers.get("X-Request-ID")
    assert response.headers.get("Content-Security-Policy")
