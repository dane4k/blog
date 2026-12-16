from sqlalchemy import select

from models import User


async def test_register_returns_public_fields(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "first_name": " Анна ",
            "last_name": " Иванова ",
            "username": "Anna_01",
            "email": "Anna@Example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "anna_01"
    assert data["email"] == "anna@example.com"
    assert data["first_name"] == "Анна"
    assert data["role"] == "author"
    assert data["is_active"] is True
    assert "password" not in data
    assert "password_hash" not in data


async def test_register_rejects_duplicate_username(client, register_user):
    await register_user("anna")

    response = await client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Другая",
            "last_name": "Анна",
            "username": "ANNA",
            "email": "other@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 409
    assert "логином" in response.json()["detail"]


async def test_register_rejects_duplicate_email(client, register_user):
    await register_user("anna", email="anna@example.com")

    response = await client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Другая",
            "last_name": "Анна",
            "username": "other",
            "email": "ANNA@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 409
    assert "email" in response.json()["detail"]


async def test_register_validation_errors(client):
    base = {
        "first_name": "Анна",
        "last_name": "Иванова",
        "username": "anna",
        "email": "anna@example.com",
        "password": "Password123",
    }
    invalid_payloads = [
        {**base, "first_name": "   "},
        {**base, "username": "a"},
        {**base, "username": "anna-1"},
        {**base, "email": "not-an-email"},
        {**base, "password": "short1"},
        {**base, "password": "onlyletters"},
        {**base, "password": "12345678"},
    ]

    for payload in invalid_payloads:
        response = await client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 422, payload
        message = response.json()["detail"][0]["msg"]
        assert any("А" <= char <= "я" or char == "ё" for char in message), message


async def test_login_by_username_and_email(client, register_user):
    await register_user("anna", email="anna@example.com")

    by_username = await client.post(
        "/api/v1/auth/login",
        json={"login": "anna", "password": "Password123"},
    )
    by_email = await client.post(
        "/api/v1/auth/login",
        json={"login": "ANNA@example.com", "password": "Password123"},
    )

    assert by_username.status_code == 200
    assert by_email.status_code == 200
    assert by_username.json()["token_type"] == "bearer"
    assert by_username.json()["access_token"]
    assert by_username.json()["refresh_token"]
    assert by_username.json()["expires_in"] == 900


async def test_login_rejects_wrong_password_and_unknown_user(
    client,
    register_user,
):
    await register_user("anna")

    wrong_password = await client.post(
        "/api/v1/auth/login",
        json={"login": "anna", "password": "Wrong12345"},
    )
    unknown_user = await client.post(
        "/api/v1/auth/login",
        json={"login": "nobody", "password": "Password123"},
    )

    assert wrong_password.status_code == 401
    assert unknown_user.status_code == 401
    assert wrong_password.json()["detail"] == unknown_user.json()["detail"]


async def test_inactive_user_cannot_login(client, create_user):
    await create_user("blocked", is_active=False)

    response = await client.post(
        "/api/v1/auth/login",
        json={"login": "blocked", "password": "Password123"},
    )

    assert response.status_code == 401


async def test_login_rate_limit(client, register_user):
    await register_user("anna")

    for _ in range(5):
        response = await client.post(
            "/api/v1/auth/login",
            json={"login": "anna", "password": "Wrong12345"},
        )
        assert response.status_code == 401

    blocked = await client.post(
        "/api/v1/auth/login",
        json={"login": "anna", "password": "Password123"},
    )

    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"] == "900"


async def test_me_requires_valid_token(client, register_user, auth_headers):
    anonymous = await client.get("/api/v1/auth/me")
    invalid = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid"},
    )

    assert anonymous.status_code == 401
    assert invalid.status_code == 401

    await register_user("anna")
    headers = await auth_headers("anna")
    response = await client.get("/api/v1/auth/me", headers=headers)

    assert response.status_code == 200
    assert response.json()["email"] == "anna@example.com"


async def test_refresh_rotates_tokens_and_detects_reuse(
    client,
    register_user,
):
    await register_user("anna")
    login = await client.post(
        "/api/v1/auth/login",
        json={"login": "anna", "password": "Password123"},
    )
    first_pair = login.json()

    refreshed = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_pair["refresh_token"]},
    )
    assert refreshed.status_code == 200
    second_pair = refreshed.json()
    assert second_pair["refresh_token"] != first_pair["refresh_token"]

    reuse = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_pair["refresh_token"]},
    )
    assert reuse.status_code == 401

    revoked_family = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": second_pair["refresh_token"]},
    )
    assert revoked_family.status_code == 401


async def test_refresh_rejects_access_token_and_garbage(
    client,
    register_user,
):
    await register_user("anna")
    login = await client.post(
        "/api/v1/auth/login",
        json={"login": "anna", "password": "Password123"},
    )
    access_token = login.json()["access_token"]

    with_access = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": access_token},
    )
    with_garbage = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "garbage"},
    )

    assert with_access.status_code == 401
    assert with_garbage.status_code == 401


async def test_logout_revokes_refresh_token(client, register_user):
    await register_user("anna")
    login = await client.post(
        "/api/v1/auth/login",
        json={"login": "anna", "password": "Password123"},
    )
    tokens = login.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    logout = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": tokens["refresh_token"]},
        headers=headers,
    )
    assert logout.status_code == 204

    me = await client.get("/api/v1/auth/me", headers=headers)
    refresh = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )

    assert me.status_code == 200
    assert refresh.status_code == 401


async def test_logout_with_invalid_refresh_returns_204(
    client,
    register_user,
):
    await register_user("anna")
    login = await client.post(
        "/api/v1/auth/login",
        json={"login": "anna", "password": "Password123"},
    )
    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}",
    }

    logout = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": "broken"},
        headers=headers,
    )

    assert logout.status_code == 204


async def test_change_password_revokes_refresh_tokens(
    client,
    register_user,
    session_factory,
):
    await register_user("anna")
    login = await client.post(
        "/api/v1/auth/login",
        json={"login": "anna", "password": "Password123"},
    )
    tokens = login.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    wrong_current = await client.post(
        "/api/v1/auth/change-password",
        json={
            "current_password": "Wrong12345",
            "new_password": "NewPassword456",
        },
        headers=headers,
    )
    assert wrong_current.status_code == 400

    same_password = await client.post(
        "/api/v1/auth/change-password",
        json={
            "current_password": "Password123",
            "new_password": "Password123",
        },
        headers=headers,
    )
    assert same_password.status_code == 400

    changed = await client.post(
        "/api/v1/auth/change-password",
        json={
            "current_password": "Password123",
            "new_password": "NewPassword456",
        },
        headers=headers,
    )
    assert changed.status_code == 204

    old_access = await client.get("/api/v1/auth/me", headers=headers)
    old_refresh = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    old_login = await client.post(
        "/api/v1/auth/login",
        json={"login": "anna", "password": "Password123"},
    )
    new_login = await client.post(
        "/api/v1/auth/login",
        json={"login": "anna", "password": "NewPassword456"},
    )

    assert old_access.status_code == 200
    assert old_refresh.status_code == 401
    assert old_login.status_code == 401
    assert new_login.status_code == 200

    async with session_factory() as session:
        user = await session.scalar(select(User).where(User.username == "anna"))
        assert user is not None
        assert user.password_hash != "NewPassword456"


async def test_change_password_requires_auth(client):
    response = await client.post(
        "/api/v1/auth/change-password",
        json={
            "current_password": "Password123",
            "new_password": "NewPassword456",
        },
    )

    assert response.status_code == 401
