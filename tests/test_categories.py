async def test_categories_list_is_public(client, create_category):
    await create_category("Наука")

    first = await client.get("/api/v1/categories")
    second = await client.get("/api/v1/categories")

    assert first.status_code == 200
    assert second.status_code == 200
    assert [item["name"] for item in first.json()] == ["Наука"]
    assert first.json() == second.json()


async def test_admin_can_create_update_and_delete_category(
    client,
    admin_headers,
):
    headers = await admin_headers()

    created = await client.post(
        "/api/v1/categories",
        json={"name": "Культура", "description": "Книги и кино"},
        headers=headers,
    )
    assert created.status_code == 201
    category_id = created.json()["id"]

    fetched = await client.get(f"/api/v1/categories/{category_id}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Культура"

    updated = await client.patch(
        f"/api/v1/categories/{category_id}",
        json={"description": "Книги, музыка и кино"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["description"] == "Книги, музыка и кино"

    listed = await client.get("/api/v1/categories")
    assert any(item["id"] == category_id for item in listed.json())

    deleted = await client.delete(
        f"/api/v1/categories/{category_id}",
        headers=headers,
    )
    assert deleted.status_code == 204

    missing = await client.get(f"/api/v1/categories/{category_id}")
    assert missing.status_code == 404


async def test_category_create_requires_admin(
    client,
    register_user,
    auth_headers,
):
    await register_user("author")
    headers = await auth_headers("author")

    anonymous = await client.post(
        "/api/v1/categories",
        json={"name": "Наука"},
    )
    author = await client.post(
        "/api/v1/categories",
        json={"name": "Наука"},
        headers=headers,
    )

    assert anonymous.status_code == 401
    assert author.status_code == 403


async def test_category_duplicate_and_validation(client, admin_headers):
    headers = await admin_headers()
    await client.post(
        "/api/v1/categories",
        json={"name": "Технологии"},
        headers=headers,
    )

    duplicate = await client.post(
        "/api/v1/categories",
        json={"name": "Технологии"},
        headers=headers,
    )
    blank = await client.post(
        "/api/v1/categories",
        json={"name": "   "},
        headers=headers,
    )
    long_description = await client.post(
        "/api/v1/categories",
        json={"name": "Другая", "description": "x" * 501},
        headers=headers,
    )

    assert duplicate.status_code == 409
    assert blank.status_code == 422
    assert long_description.status_code == 422


async def test_category_update_duplicate_name(client, admin_headers):
    headers = await admin_headers()
    first = await client.post(
        "/api/v1/categories",
        json={"name": "Наука"},
        headers=headers,
    )
    second = await client.post(
        "/api/v1/categories",
        json={"name": "Культура"},
        headers=headers,
    )

    response = await client.patch(
        f"/api/v1/categories/{second.json()['id']}",
        json={"name": "Наука"},
        headers=headers,
    )

    assert response.status_code == 409
    assert first.status_code == 201


async def test_cannot_delete_category_with_articles(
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
    category = await create_category("Технологии")
    await create_article(author, category.id)

    response = await client.delete(
        f"/api/v1/categories/{category.id}",
        headers=admin,
    )

    assert response.status_code == 409
    assert "статьи" in response.json()["detail"]


async def test_category_not_found(client, admin_headers):
    headers = await admin_headers()

    missing = await client.get("/api/v1/categories/999")
    update = await client.patch(
        "/api/v1/categories/999",
        json={"name": "Нет"},
        headers=headers,
    )
    delete = await client.delete("/api/v1/categories/999", headers=headers)

    assert missing.status_code == 404
    assert update.status_code == 404
    assert delete.status_code == 404
