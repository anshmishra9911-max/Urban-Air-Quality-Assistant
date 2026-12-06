

def test_rate_limit_returns_429(tmp_path):
    from app import create_app

    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "rate-limit-test-secret",
        "SQLALCHEMY_DATABASE_URI": (
            f"sqlite:///{tmp_path / 'limits.db'}"
        ),
        "DATABASE_URL": (
            f"sqlite:///{tmp_path / 'limits.db'}"
        ),
        "WTF_CSRF_ENABLED": False,
        "RATELIMIT_ENABLED": True,
        "RATELIMIT_STORAGE_URI": "memory://",
        "RATELIMIT_DEFAULT": "2 per hour",
    })

    with application.app_context():
        from app import db
        db.create_all()

    client = application.test_client()

    responses = [
        client.get("/healthz")
        for _ in range(5)
    ]

    assert any(
        response.status_code == 429
        for response in responses
    )
