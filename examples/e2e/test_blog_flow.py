from models import UserRole


async def test_full_blog_lifecycle(
    client,
    create_user,
    register_user,
):
    await create_user("admin", UserRole.admin, email="admin@example.com")
    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"login": "admin", "password": "Password123"},
    )
    assert admin_login.status_code == 200
    admin_headers = {
        "Authorization": f"Bearer {admin_login.json()['access_token']}",
    }

    category = await client.post(
        "/api/v1/categories",
        json={
            "name": "Технологии",
            "description": "О технологиях",
        },
        headers=admin_headers,
    )
    assert category.status_code == 201
    category_id = category.json()["id"]

    await register_user(
        "author",
        email="author@example.com",
        first_name="Анна",
        last_name="Иванова",
    )
    author_login = await client.post(
        "/api/v1/auth/login",
        json={"login": "author", "password": "Password123"},
    )
    author_headers = {
        "Authorization": f"Bearer {author_login.json()['access_token']}",
    }

    draft = await client.post(
        "/api/v1/articles",
        json={
            "title": "Как я собирал блог",
            "content": "Сделал блог, получилось отлично",
            "category_id": category_id,
            "status": "draft",
        },
        headers=author_headers,
    )
    assert draft.status_code == 201
    article = draft.json()
    article_id = article["id"]
    assert article["status"] == "draft"
    assert article["sentiment"] == "positive"
    assert article["age_limit"] == 0
    assert article["published_at"] is None

    published = await client.post(
        f"/api/v1/articles/{article_id}/publish",
        headers=author_headers,
    )
    assert published.status_code == 200
    assert published.json()["status"] == "published"
    assert published.json()["published_at"] is not None

    await register_user("reader", email="reader@example.com")
    reader_login = await client.post(
        "/api/v1/auth/login",
        json={"login": "reader", "password": "Password123"},
    )
    reader_headers = {
        "Authorization": f"Bearer {reader_login.json()['access_token']}",
    }

    listing = await client.get(
        "/api/v1/articles",
        params={"category_id": category_id},
    )
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["id"] == article_id

    detail = await client.get(f"/api/v1/articles/{article_id}")
    assert detail.status_code == 200
    assert detail.json()["views_count"] == 1

    liked = await client.post(
        f"/api/v1/articles/{article_id}/like",
        headers=reader_headers,
    )
    assert liked.status_code == 200
    assert liked.json()["likes_count"] == 1

    comment = await client.post(
        f"/api/v1/articles/{article_id}/comments",
        json={"content": "Спасибо"},
        headers=reader_headers,
    )
    assert comment.status_code == 201
    comment_id = comment.json()["id"]
    assert comment.json()["status"] == "pending"

    public_comments = await client.get(f"/api/v1/articles/{article_id}/comments")
    assert public_comments.json()["total"] == 0

    moderator_info = await register_user(
        "moderator",
        email="moderator@example.com",
    )
    promoted = await client.patch(
        f"/api/v1/admin/users/{moderator_info['id']}/role",
        json={"role": "moderator"},
        headers=admin_headers,
    )
    assert promoted.status_code == 200
    moderator_login = await client.post(
        "/api/v1/auth/login",
        json={"login": "moderator", "password": "Password123"},
    )
    moderator_headers = {
        "Authorization": f"Bearer {moderator_login.json()['access_token']}",
    }

    pending = await client.get(
        "/api/v1/comments/moderation",
        params={"status": "pending"},
        headers=moderator_headers,
    )
    assert pending.status_code == 200
    assert pending.json()["total"] == 1

    approved = await client.post(
        f"/api/v1/comments/{comment_id}/moderate",
        json={"status": "approved"},
        headers=moderator_headers,
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    public_comments = await client.get(f"/api/v1/articles/{article_id}/comments")
    assert public_comments.json()["total"] == 1

    stats = await client.get(
        f"/api/v1/articles/{article_id}/statistics",
        headers=author_headers,
    )
    assert stats.status_code == 200
    assert stats.json()["views_count"] == 1
    assert stats.json()["likes_count"] == 1
    assert stats.json()["comments_approved"] == 1
    assert stats.json()["comments_pending"] == 0

    updated = await client.patch(
        f"/api/v1/articles/{article_id}",
        json={
            "content": "Скучный текст про казино",
        },
        headers=author_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["sentiment"] == "negative"
    assert updated.json()["age_limit"] == 18

    unliked = await client.delete(
        f"/api/v1/articles/{article_id}/like",
        headers=reader_headers,
    )
    assert unliked.json()["likes_count"] == 0

    stats_after_unlike = await client.get(
        f"/api/v1/articles/{article_id}/statistics",
        headers=author_headers,
    )
    assert stats_after_unlike.json()["likes_count"] == 0

    deleted = await client.delete(
        f"/api/v1/articles/{article_id}",
        headers=author_headers,
    )
    assert deleted.status_code == 204

    after_delete = await client.get(f"/api/v1/articles/{article_id}")
    assert after_delete.status_code == 404
