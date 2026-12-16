from datetime import timedelta

from core.time import utc_now
from models import UserRole


async def test_create_draft_analyzes_content(
    client,
    register_user,
    auth_headers,
    create_category,
):
    await register_user("author")
    headers = await auth_headers("author")
    category = await create_category("Технологии")

    response = await client.post(
        "/api/v1/articles",
        json={
            "title": "Как читать код",
            "content": "Отличный материал про чтение кода.",
            "category_id": category.id,
        },
        headers=headers,
    )

    assert response.status_code == 201
    article = response.json()
    assert article["status"] == "draft"
    assert article["published_at"] is None
    assert article["sentiment"] == "positive"
    assert article["sentiment_score"] > 0
    assert article["age_limit"] == 0
    assert article["summary"] == "Отличный материал про чтение кода."
    assert article["author"]["username"] == "author"
    assert article["category"]["name"] == "Технологии"
    assert article["likes_count"] == 0
    assert article["comments_count"] == 0


async def test_create_published_article(
    client,
    register_user,
    auth_headers,
    create_category,
):
    await register_user("author")
    headers = await auth_headers("author")
    category = await create_category("Наука")

    response = await client.post(
        "/api/v1/articles",
        json={
            "title": "Статья",
            "content": "Спасибо за статью.",
            "category_id": category.id,
            "status": "published",
            "summary": "Описание",
        },
        headers=headers,
    )

    assert response.status_code == 201
    article = response.json()
    assert article["status"] == "published"
    assert article["published_at"] is not None
    assert article["summary"] == "Описание"

    public_list = await client.get("/api/v1/articles")
    assert public_list.status_code == 200
    assert public_list.json()["total"] == 1
    assert public_list.json()["items"][0]["id"] == article["id"]


async def test_create_article_permissions(
    client,
    register_user,
    auth_headers,
    create_user,
    create_category,
):
    category = await create_category("Наука")
    await create_user("reader", UserRole.reader)
    reader_headers = await auth_headers("reader")
    payload = {
        "title": "Заголовок",
        "content": "Длинный текст. длинный. Длинный. Длинный. длинный",
        "category_id": category.id,
    }

    anonymous = await client.post("/api/v1/articles", json=payload)
    reader = await client.post(
        "/api/v1/articles",
        json=payload,
        headers=reader_headers,
    )

    assert anonymous.status_code == 401
    assert reader.status_code == 403


async def test_create_article_validation(
    client,
    register_user,
    auth_headers,
    create_category,
):
    await register_user("author")
    headers = await auth_headers("author")
    category = await create_category("Наука")
    base = {
        "title": "заголовок",
        "content": "Это текст - содержание статьи..",
        "category_id": category.id,
    }

    missing_category = await client.post(
        "/api/v1/articles",
        json={**base, "category_id": 999},
        headers=headers,
    )
    invalid_payloads = [
        {**base, "title": "  "},
        {**base, "title": "ab"},
        {**base, "content": "short"},
        {**base, "content": "          "},
        {**base, "category_id": 0},
        {**base, "status": "archived"},
        {**base, "summary": "x" * 501},
    ]

    assert missing_category.status_code == 404
    for payload in invalid_payloads:
        response = await client.post(
            "/api/v1/articles",
            json=payload,
            headers=headers,
        )
        assert response.status_code == 422, payload


async def test_get_article_visibility_and_views(
    client,
    register_user,
    auth_headers,
    moderator_headers,
    create_user,
    create_category,
    create_article,
):
    author_info = await register_user("author")
    author = await auth_headers("author")
    await register_user("other")
    other = await auth_headers("other")
    moderator = await moderator_headers()
    category = await create_category("Технологии")

    draft = await create_article(author, category.id)

    owner_draft = await client.get(
        f"/api/v1/articles/{draft['id']}",
        headers=author,
    )
    anonymous_draft = await client.get(f"/api/v1/articles/{draft['id']}")
    other_draft = await client.get(
        f"/api/v1/articles/{draft['id']}",
        headers=other,
    )
    moderator_draft = await client.get(
        f"/api/v1/articles/{draft['id']}",
        headers=moderator,
    )

    assert owner_draft.status_code == 200
    assert owner_draft.json()["views_count"] == 0
    assert anonymous_draft.status_code == 404
    assert other_draft.status_code == 404
    assert moderator_draft.status_code == 200

    published = await client.post(
        f"/api/v1/articles/{draft['id']}/publish",
        headers=author,
    )
    assert published.status_code == 200

    first_view = await client.get(f"/api/v1/articles/{draft['id']}")
    second_view = await client.get(f"/api/v1/articles/{draft['id']}")

    assert first_view.status_code == 200
    assert first_view.json()["views_count"] == 1
    assert second_view.json()["views_count"] == 2
    assert first_view.json()["author"]["id"] == author_info["id"]
    missing = await client.get("/api/v1/articles/999")
    assert missing.status_code == 404


async def test_public_list_filters_and_pagination(
    client,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    await register_user("author")
    author = await auth_headers("author")
    await register_user("second")
    second = await auth_headers("second")
    tech = await create_category("Технологии")
    science = await create_category("Наука")

    first = await create_article(
        author,
        tech.id,
        title="Python обзор",
        content="Отличный обзор языка.",
        status="published",
    )
    await create_article(
        author,
        science.id,
        title="Ошибки в экспериментах",
        content="Плохой результат в экспериментах.",
        status="published",
    )
    await create_article(
        second,
        tech.id,
        title="Нейросети для всех",
        content="Нейтральный обзор.",
        status="published",
        summary="Коротко о нейросетях",
    )
    await create_article(
        author,
        tech.id,
        title="Черновик",
        content="Это черновик, он еще не опуьбликован.",
        status="draft",
    )

    all_items = await client.get("/api/v1/articles")
    by_category = await client.get(
        "/api/v1/articles",
        params={"category_id": science.id},
    )
    by_author = await client.get(
        "/api/v1/articles",
        params={"author_id": first["author"]["id"]},
    )
    by_sentiment = await client.get(
        "/api/v1/articles",
        params={"sentiment": "negative"},
    )
    by_search = await client.get(
        "/api/v1/articles",
        params={"search": "нейросет"},
    )

    assert all_items.status_code == 200
    assert all_items.json()["total"] == 3
    assert by_category.json()["total"] == 1
    assert by_author.json()["total"] == 2
    assert by_sentiment.json()["total"] == 1
    assert by_search.json()["total"] == 1
    assert by_search.json()["items"][0]["title"] == "Нейросети для всех"

    page_one = await client.get(
        "/api/v1/articles",
        params={"page": 1, "size": 2},
    )
    page_two = await client.get(
        "/api/v1/articles",
        params={"page": 2, "size": 2},
    )

    assert page_one.json()["pages"] == 2
    assert len(page_one.json()["items"]) == 2
    assert len(page_two.json()["items"]) == 1


async def test_public_list_age_and_date_filters(
    client,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    await register_user("author")
    author = await auth_headers("author")
    category = await create_category("Культура")
    await create_article(
        author,
        category.id,
        title="Взрослый материал",
        content="Текст про казино и азартные игры.",
        status="published",
    )

    adult = await client.get("/api/v1/articles", params={"age_limit": 18})
    assert adult.status_code == 200, adult.text
    children = await client.get("/api/v1/articles", params={"age_limit": 0})
    yesterday = (utc_now() - timedelta(days=1)).isoformat()
    tomorrow = (utc_now() + timedelta(days=1)).isoformat()
    in_range = await client.get(
        "/api/v1/articles",
        params={"date_from": yesterday, "date_to": tomorrow},
    )
    out_of_range = await client.get(
        "/api/v1/articles",
        params={"date_to": yesterday},
    )

    assert adult.json()["total"] == 1
    assert children.json()["total"] == 0
    assert in_range.json()["total"] == 1
    assert out_of_range.json()["total"] == 0


async def test_public_list_validation(
    client,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    await register_user("author")
    author = await auth_headers("author")
    category = await create_category("Наука")
    await create_article(author, category.id, status="published")

    bad_page = await client.get("/api/v1/articles", params={"page": 0})
    bad_size = await client.get("/api/v1/articles", params={"size": 101})
    bad_age = await client.get(
        "/api/v1/articles",
        params={"age_limit": 13},
    )
    bad_dates = await client.get(
        "/api/v1/articles",
        params={
            "date_from": "2026-01-02T00:00:00",
            "date_to": "2026-01-01T00:00:00",
        },
    )

    assert bad_page.status_code == 422
    assert bad_size.status_code == 422
    assert bad_age.status_code == 422
    assert bad_dates.status_code == 400


async def test_search_with_sql_metacharacters_is_safe(
    client,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    await register_user("author")
    author = await auth_headers("author")
    category = await create_category("Наука")
    await create_article(author, category.id, status="published")

    response = await client.get(
        "/api/v1/articles",
        params={"search": "' OR 1=1 --"},
    )
    wildcard = await client.get(
        "/api/v1/articles",
        params={"search": "%"},
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert wildcard.status_code == 200
    assert wildcard.json()["total"] == 0


async def test_list_my_articles_and_status_filter(
    client,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    await register_user("author")
    author = await auth_headers("author")
    await register_user("other")
    other = await auth_headers("other")
    category = await create_category("Наука")

    draft = await create_article(author, category.id, title="Черновик")
    published = await create_article(
        author,
        category.id,
        title="Публикация",
        status="published",
    )
    await create_article(other, category.id, title="Чужой черновик")

    all_mine = await client.get("/api/v1/articles/my", headers=author)
    drafts = await client.get(
        "/api/v1/articles/my",
        params={"status": "draft"},
        headers=author,
    )
    published_only = await client.get(
        "/api/v1/articles/my",
        params={"status": "published"},
        headers=author,
    )
    anonymous = await client.get("/api/v1/articles/my")

    assert all_mine.json()["total"] == 2
    assert drafts.json()["total"] == 1
    assert drafts.json()["items"][0]["id"] == draft["id"]
    assert published_only.json()["total"] == 1
    assert published_only.json()["items"][0]["id"] == published["id"]
    assert anonymous.status_code == 401


async def test_update_article_and_reanalyze(
    client,
    register_user,
    auth_headers,
    admin_headers,
    create_category,
    create_article,
):
    await register_user("author")
    author = await auth_headers("author")
    await register_user("other")
    other = await auth_headers("other")
    admin = await admin_headers()
    category = await create_category("Наука")
    second_category = await create_category("Культура")
    article = await create_article(
        author,
        category.id,
        title="Спокойный обзор",
        content="Хороший материал про книги.",
    )

    updated = await client.patch(
        f"/api/v1/articles/{article['id']}",
        json={
            "content": "Плохой текст про казино и азартные игры",
            "category_id": second_category.id,
            "summary": None,
        },
        headers=author,
    )
    by_other = await client.patch(
        f"/api/v1/articles/{article['id']}",
        json={"title": "Чужое изменение"},
        headers=other,
    )
    by_admin = await client.patch(
        f"/api/v1/articles/{article['id']}",
        json={"summary": "Описание от администратора"},
        headers=admin,
    )
    missing_category = await client.patch(
        f"/api/v1/articles/{article['id']}",
        json={"category_id": 999},
        headers=author,
    )
    invalid = await client.patch(
        f"/api/v1/articles/{article['id']}",
        json={"title": "  "},
        headers=author,
    )

    assert updated.status_code == 200
    updated_data = updated.json()
    assert updated_data["sentiment"] == "negative"
    assert updated_data["age_limit"] == 18
    assert updated_data["category"]["name"] == "Культура"
    assert updated_data["summary"] is None
    assert by_other.status_code == 403
    assert by_admin.status_code == 200
    assert by_admin.json()["summary"] == "Описание от администратора"
    assert missing_category.status_code == 404
    assert invalid.status_code == 422


async def test_delete_article_permissions(
    client,
    register_user,
    auth_headers,
    admin_headers,
    create_category,
    create_article,
):
    await register_user("author")
    author = await auth_headers("author")
    await register_user("other")
    other = await auth_headers("other")
    admin = await admin_headers()
    category = await create_category("Наука")
    own = await create_article(author, category.id)
    foreign = await create_article(author, category.id)

    denied = await client.delete(
        f"/api/v1/articles/{own['id']}",
        headers=other,
    )
    deleted = await client.delete(
        f"/api/v1/articles/{own['id']}",
        headers=author,
    )
    deleted_by_admin = await client.delete(
        f"/api/v1/articles/{foreign['id']}",
        headers=admin,
    )
    anonymous = await client.delete(f"/api/v1/articles/{foreign['id']}")

    assert denied.status_code == 403
    assert deleted.status_code == 204
    assert deleted_by_admin.status_code == 204
    assert anonymous.status_code == 401
    deleted_read = await client.get(f"/api/v1/articles/{own['id']}")
    assert deleted_read.status_code == 404


async def test_publish_article(
    client,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    await register_user("author")
    author = await auth_headers("author")
    await register_user("other")
    other = await auth_headers("other")
    category = await create_category("Наука")
    article = await create_article(author, category.id)

    denied = await client.post(
        f"/api/v1/articles/{article['id']}/publish",
        headers=other,
    )
    published = await client.post(
        f"/api/v1/articles/{article['id']}/publish",
        headers=author,
    )
    repeated = await client.post(
        f"/api/v1/articles/{article['id']}/publish",
        headers=author,
    )
    missing = await client.post(
        "/api/v1/articles/999/publish",
        headers=author,
    )

    assert denied.status_code == 403
    assert published.status_code == 200
    assert published.json()["status"] == "published"
    assert published.json()["published_at"] is not None
    assert repeated.status_code == 409
    assert missing.status_code == 404


async def test_like_and_unlike(
    client,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    await register_user("author")
    author = await auth_headers("author")
    await register_user("reader")
    reader = await auth_headers("reader")
    category = await create_category("Наука")
    draft = await create_article(author, category.id)
    article = await create_article(
        author,
        category.id,
        status="published",
    )

    draft_like = await client.post(
        f"/api/v1/articles/{draft['id']}/like",
        headers=reader,
    )
    first = await client.post(
        f"/api/v1/articles/{article['id']}/like",
        headers=reader,
    )
    repeated = await client.post(
        f"/api/v1/articles/{article['id']}/like",
        headers=reader,
    )
    public_list = await client.get("/api/v1/articles")
    unliked = await client.delete(
        f"/api/v1/articles/{article['id']}/like",
        headers=reader,
    )
    repeated_unlike = await client.delete(
        f"/api/v1/articles/{article['id']}/like",
        headers=reader,
    )
    anonymous = await client.post(f"/api/v1/articles/{article['id']}/like")

    assert draft_like.status_code == 404
    assert first.status_code == 200
    assert first.json() == {"liked": True, "likes_count": 1}
    assert repeated.json() == {"liked": True, "likes_count": 1}
    assert public_list.json()["items"][0]["likes_count"] == 1
    assert unliked.json() == {"liked": False, "likes_count": 0}
    assert repeated_unlike.json() == {"liked": False, "likes_count": 0}
    assert anonymous.status_code == 401


async def test_article_statistics(
    client,
    register_user,
    auth_headers,
    moderator_headers,
    create_category,
    create_article,
):
    await register_user("author")
    author = await auth_headers("author")
    await register_user("reader")
    reader = await auth_headers("reader")
    moderator = await moderator_headers()
    category = await create_category("Наука")
    article = await create_article(
        author,
        category.id,
        content="Отличный и полезный материал",
        status="published",
    )
    article_id = article["id"]

    await client.get(f"/api/v1/articles/{article_id}")
    await client.post(f"/api/v1/articles/{article_id}/like", headers=reader)
    first_comment = await client.post(
        f"/api/v1/articles/{article_id}/comments",
        json={"content": "Первый комментарий"},
        headers=reader,
    )
    await client.post(
        f"/api/v1/articles/{article_id}/comments",
        json={"content": "Второй комментарий"},
        headers=reader,
    )
    await client.post(
        f"/api/v1/comments/{first_comment.json()['id']}/moderate",
        json={"status": "approved"},
        headers=moderator,
    )

    stats = await client.get(
        f"/api/v1/articles/{article_id}/statistics",
        headers=author,
    )
    by_moderator = await client.get(
        f"/api/v1/articles/{article_id}/statistics",
        headers=moderator,
    )
    anonymous = await client.get(f"/api/v1/articles/{article_id}/statistics")

    assert stats.status_code == 200
    data = stats.json()
    assert data["views_count"] == 1
    assert data["likes_count"] == 1
    assert data["comments_total"] == 2
    assert data["comments_approved"] == 1
    assert data["comments_pending"] == 1
    assert data["sentiment"] == "positive"
    assert by_moderator.status_code == 200
    assert anonymous.status_code == 401
