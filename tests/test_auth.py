
from app.models import User
from app.security import hash_password, verify_password


def test_password_hash_is_not_plaintext():
    password = "StrongFamilyPassword!123"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(hashed, password)


def test_wrong_password_rejected():
    hashed = hash_password("CorrectPassword!123")

    assert not verify_password(
        hashed,
        "WrongPassword!123",
    )


def test_register_page_loads(client):
    response = client.get("/register")

    assert response.status_code == 200


def test_login_page_loads(client):
    response = client.get("/login")

    assert response.status_code == 200


def test_invalid_login_uses_generic_error(client):
    response = client.post(
        "/login",
        data={
            "email": "unknown@example.test",
            "password": "WrongPassword!123",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"unknown@example.test" not in response.data


def test_inactive_user_cannot_access_dashboard(
    app,
    client,
    user,
):
    with app.app_context():
        account = User.query.get(user)
        account.is_active = False
        from app import db
        db.session.commit()

    with client.session_transaction() as session:
        session["user_id"] = user

    response = client.get("/dashboard")

    assert response.status_code in (302, 401, 403)
