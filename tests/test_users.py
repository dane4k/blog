async def test_public_profile_hides_email_and_missing_user(
    client,
    create_user,
):
    user = await create_user("anna")

    response = await client.get(f"/api/v1/users/{user.id}")
    missing = await client.get("/api/v1/users/999")
    invalid = await client.get("/api/v1/users/0")

    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "anna"
    assert data["role"] == "author"
    assert "email" not in data
    assert missing.status_code == 404
    assert invalid.status_code == 422


async def test_update_me(
    client,
    register_user,
    auth_headers,
):
    await register_user("anna")
    headers = await auth_headers("anna")

    updated = await client.patch(
        "/api/v1/users/me",
        json={
            "first_name": "Анна",
            "last_name": "Смирнова",
            "bio": "Пишу понемногу",
        },
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["last_name"] == "Смирнова"
    assert updated.json()["bio"] == "Пишу понемногу"

    cleared = await client.patch(
        "/api/v1/users/me",
        json={"bio": ""},
        headers=headers,
    )
    assert cleared.status_code == 200
    assert cleared.json()["bio"] is None

    invalid = await client.patch(
        "/api/v1/users/me",
        json={"first_name": "   "},
        headers=headers,
    )
    assert invalid.status_code == 422


async def test_update_me_requires_auth(client):
    response = await client.patch(
        "/api/v1/users/me",
        json={"first_name": "Анна"},
    )

    assert response.status_code == 401


async def test_user_articles_show_only_published(
    client,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    author = await register_user("author")
    headers = await auth_headers("author")
    category = await create_category("Технологии")

    await create_article(
        headers,
        category.id,
        title="Черновик",
        status="draft",
    )
    published = await create_article(
        headers,
        category.id,
        title="Статья",
        status="published",
    )

    response = await client.get(f"/api/v1/users/{author['id']}/articles")
    missing = await client.get("/api/v1/users/999/articles")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == published["id"]
    assert missing.status_code == 404
