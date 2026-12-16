from models import UserRole


async def test_admin_can_list_and_filter_users(
    client,
    admin_headers,
    create_user,
):
    admin = await admin_headers()
    await create_user("anna")
    await create_user("moder", UserRole.moderator)

    all_users = await client.get("/api/v1/admin/users", headers=admin)
    moderators = await client.get(
        "/api/v1/admin/users",
        params={"role": "moderator"},
        headers=admin,
    )
    search = await client.get(
        "/api/v1/admin/users",
        params={"search": "ann"},
        headers=admin,
    )
    page = await client.get(
        "/api/v1/admin/users",
        params={"page": 1, "size": 2},
        headers=admin,
    )

    assert all_users.status_code == 200
    assert all_users.json()["total"] == 3
    assert moderators.json()["total"] == 1
    assert moderators.json()["items"][0]["username"] == "moder"
    assert search.json()["total"] == 1
    assert search.json()["items"][0]["username"] == "anna"
    assert len(page.json()["items"]) == 2
    assert page.json()["pages"] == 2


async def test_admin_user_list_permissions(client, create_user):
    await create_user("reader", UserRole.reader)

    response = await client.get("/api/v1/admin/users")
    login = await client.post(
        "/api/v1/auth/login",
        json={"login": "reader", "password": "Password123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    forbidden = await client.get(
        "/api/v1/admin/users",
        headers=headers,
    )

    assert response.status_code == 401
    assert forbidden.status_code == 403


async def test_admin_can_change_role(
    client,
    admin_headers,
    create_user,
    auth_headers,
    create_category,
):
    admin = await admin_headers()
    reader = await create_user("reader", UserRole.reader)
    category = await create_category("Наука")

    updated = await client.patch(
        f"/api/v1/admin/users/{reader.id}/role",
        json={"role": "author"},
        headers=admin,
    )
    headers = await auth_headers("reader")
    article = await client.post(
        "/api/v1/articles",
        json={
            "title": "Новая статья",
            "content": "Текст для проверки публикации.",
            "category_id": category.id,
        },
        headers=headers,
    )

    assert updated.status_code == 200
    assert updated.json()["role"] == "author"
    assert article.status_code == 201


async def test_admin_role_change_validation(
    client,
    admin_headers,
    create_user,
):
    admin = await admin_headers()
    me = await client.get("/api/v1/auth/me", headers=admin)
    reader = await create_user("reader", UserRole.reader)
    await create_user("other", UserRole.reader)
    other_login = await client.post(
        "/api/v1/auth/login",
        json={"login": "other", "password": "Password123"},
    )
    other_headers = {
        "Authorization": f"Bearer {other_login.json()['access_token']}",
    }

    self_demotion = await client.patch(
        f"/api/v1/admin/users/{me.json()['id']}/role",
        json={"role": "author"},
        headers=admin,
    )
    invalid_role = await client.patch(
        f"/api/v1/admin/users/{reader.id}/role",
        json={"role": "superuser"},
        headers=admin,
    )
    missing = await client.patch(
        "/api/v1/admin/users/999/role",
        json={"role": "author"},
        headers=admin,
    )
    forbidden = await client.patch(
        f"/api/v1/admin/users/{reader.id}/role",
        json={"role": "author"},
        headers=other_headers,
    )

    assert self_demotion.status_code == 400
    assert invalid_role.status_code == 422
    assert missing.status_code == 404
    assert forbidden.status_code == 403


async def test_admin_statistics(
    client,
    admin_headers,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    admin = await admin_headers()
    await register_user("author")
    author = await auth_headers("author")
    await register_user("reader")
    reader = await auth_headers("reader")
    category = await create_category("Наука")

    draft = await create_article(author, category.id)
    published = await create_article(
        author,
        category.id,
        title="Опубликованная",
        status="published",
    )
    await client.post(
        f"/api/v1/articles/{published['id']}/like",
        headers=reader,
    )
    await client.post(
        f"/api/v1/articles/{published['id']}/comments",
        json={"content": "Комментарий"},
        headers=reader,
    )

    stats = await client.get("/api/v1/admin/statistics", headers=admin)
    author_stats = await client.get(
        "/api/v1/admin/statistics",
        headers=author,
    )
    anonymous = await client.get("/api/v1/admin/statistics")

    assert stats.status_code == 200
    data = stats.json()
    assert data["users_total"] == 3
    assert data["categories_total"] == 1
    assert data["articles_total"] == 2
    assert data["articles_published"] == 1
    assert data["comments_total"] == 1
    assert data["comments_pending"] == 1
    assert data["likes_total"] == 1
    assert draft["status"] == "draft"
    assert author_stats.status_code == 403
    assert anonymous.status_code == 401
