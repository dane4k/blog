async def create_published_article(
    client,
    register_user,
    auth_headers,
    create_category,
    create_article,
    username: str = "author",
):
    await register_user(username)
    headers = await auth_headers(username)
    category = await create_category(f"Категория {username}")
    article = await create_article(
        headers,
        category.id,
        status="published",
    )
    return headers, article


async def test_create_comment_is_pending_and_visible_to_author(
    client,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    author, article = await create_published_article(
        client,
        register_user,
        auth_headers,
        create_category,
        create_article,
    )
    await register_user("reader")
    reader = await auth_headers("reader")

    created = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Спасибо за статью"},
        headers=reader,
    )
    assert created.status_code == 201
    comment = created.json()
    assert comment["status"] == "pending"
    assert comment["author"]["username"] == "reader"

    public = await client.get(f"/api/v1/articles/{article['id']}/comments")
    as_reader = await client.get(
        f"/api/v1/articles/{article['id']}/comments",
        headers=reader,
    )
    as_other = await client.get(
        f"/api/v1/articles/{article['id']}/comments",
        headers=author,
    )
    public_item = await client.get(f"/api/v1/comments/{comment['id']}")
    author_item = await client.get(
        f"/api/v1/comments/{comment['id']}",
        headers=reader,
    )

    assert public.json()["total"] == 0
    assert as_reader.json()["total"] == 1
    assert as_other.json()["total"] == 0
    assert public_item.status_code == 404
    assert author_item.status_code == 200


async def test_comment_requires_published_article_and_auth(
    client,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    await register_user("author")
    author = await auth_headers("author")
    category = await create_category("Наука")
    draft = await create_article(author, category.id)

    anonymous = await client.post(
        f"/api/v1/articles/{draft['id']}/comments",
        json={"content": "Комментарий"},
    )
    on_draft = await client.post(
        f"/api/v1/articles/{draft['id']}/comments",
        json={"content": "Комментарий"},
        headers=author,
    )
    on_missing = await client.post(
        "/api/v1/articles/999/comments",
        json={"content": "Комментарий"},
        headers=author,
    )

    assert anonymous.status_code == 401
    assert on_draft.status_code == 404
    assert on_missing.status_code == 404


async def test_comment_validation(
    client,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    author, article = await create_published_article(
        client,
        register_user,
        auth_headers,
        create_category,
        create_article,
    )

    blank = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "   "},
        headers=author,
    )
    too_long = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "x" * 2001},
        headers=author,
    )
    bad_parent = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Ответ", "parent_id": 0},
        headers=author,
    )

    assert blank.status_code == 422
    assert too_long.status_code == 422
    assert bad_parent.status_code == 422


async def test_reply_to_comment(
    client,
    register_user,
    auth_headers,
    moderator_headers,
    create_category,
    create_article,
):
    author, article = await create_published_article(
        client,
        register_user,
        auth_headers,
        create_category,
        create_article,
    )
    await register_user("reader")
    reader = await auth_headers("reader")
    moderator = await moderator_headers()

    parent = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Первый комментарий"},
        headers=reader,
    )
    parent_id = parent.json()["id"]

    reply_to_pending = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Ответ", "parent_id": parent_id},
        headers=author,
    )
    await client.post(
        f"/api/v1/comments/{parent_id}/moderate",
        json={"status": "approved"},
        headers=moderator,
    )
    reply = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Ответ", "parent_id": parent_id},
        headers=author,
    )
    missing_parent = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Ответ", "parent_id": 999},
        headers=author,
    )

    assert reply_to_pending.status_code == 400
    assert reply.status_code == 201
    assert reply.json()["parent_id"] == parent_id
    assert missing_parent.status_code == 400


async def test_moderation_flow_and_article_counts(
    client,
    register_user,
    auth_headers,
    moderator_headers,
    create_category,
    create_article,
):
    author, article = await create_published_article(
        client,
        register_user,
        auth_headers,
        create_category,
        create_article,
    )
    await register_user("reader")
    reader = await auth_headers("reader")
    moderator = await moderator_headers()

    created = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "На проверку"},
        headers=reader,
    )
    comment_id = created.json()["id"]

    denied = await client.post(
        f"/api/v1/comments/{comment_id}/moderate",
        json={"status": "approved"},
        headers=author,
    )
    invalid_status = await client.post(
        f"/api/v1/comments/{comment_id}/moderate",
        json={"status": "pending"},
        headers=moderator,
    )
    pending_list = await client.get(
        "/api/v1/comments/moderation",
        params={"status": "pending"},
        headers=moderator,
    )
    approved = await client.post(
        f"/api/v1/comments/{comment_id}/moderate",
        json={"status": "approved"},
        headers=moderator,
    )
    approved_again = await client.post(
        f"/api/v1/comments/{comment_id}/moderate",
        json={"status": "approved"},
        headers=moderator,
    )
    public = await client.get(f"/api/v1/articles/{article['id']}/comments")
    article_list = await client.get("/api/v1/articles")

    assert denied.status_code == 403
    assert invalid_status.status_code == 422
    assert pending_list.status_code == 200
    assert pending_list.json()["total"] == 1
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved_again.status_code == 200
    assert public.json()["total"] == 1
    assert article_list.json()["items"][0]["comments_count"] == 1

    rejected = await client.post(
        f"/api/v1/comments/{comment_id}/moderate",
        json={"status": "rejected"},
        headers=moderator,
    )
    public_after_reject = await client.get(f"/api/v1/articles/{article['id']}/comments")

    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    assert public_after_reject.json()["total"] == 0


async def test_moderation_list_filters_and_permissions(
    client,
    register_user,
    auth_headers,
    moderator_headers,
    create_category,
    create_article,
):
    author, article = await create_published_article(
        client,
        register_user,
        auth_headers,
        create_category,
        create_article,
    )
    moderator = await moderator_headers()
    await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Первый"},
        headers=author,
    )
    second = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Второй"},
        headers=author,
    )
    await client.post(
        f"/api/v1/comments/{second.json()['id']}/moderate",
        json={"status": "rejected"},
        headers=moderator,
    )

    rejected = await client.get(
        "/api/v1/comments/moderation",
        params={"status": "rejected", "article_id": article["id"]},
        headers=moderator,
    )
    by_author = await client.get(
        "/api/v1/comments/moderation",
        headers=author,
    )
    anonymous = await client.get("/api/v1/comments/moderation")
    missing_article = await client.get(
        "/api/v1/comments/moderation",
        params={"article_id": 999},
        headers=moderator,
    )

    assert rejected.status_code == 200
    assert rejected.json()["total"] == 1
    assert rejected.json()["items"][0]["content"] == "Второй"
    assert by_author.status_code == 403
    assert anonymous.status_code == 401
    assert missing_article.status_code == 404


async def test_update_comment_resets_moderation(
    client,
    register_user,
    auth_headers,
    moderator_headers,
    create_category,
    create_article,
):
    author, article = await create_published_article(
        client,
        register_user,
        auth_headers,
        create_category,
        create_article,
    )
    await register_user("reader")
    reader = await auth_headers("reader")
    moderator = await moderator_headers()
    created = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Привет"},
        headers=reader,
    )
    comment_id = created.json()["id"]
    await client.post(
        f"/api/v1/comments/{comment_id}/moderate",
        json={"status": "approved"},
        headers=moderator,
    )

    by_other = await client.patch(
        f"/api/v1/comments/{comment_id}",
        json={"content": "Чужое изменение"},
        headers=author,
    )
    updated = await client.patch(
        f"/api/v1/comments/{comment_id}",
        json={"content": "Привет, исправил"},
        headers=reader,
    )
    public = await client.get(f"/api/v1/articles/{article['id']}/comments")

    assert by_other.status_code == 403
    assert updated.status_code == 200
    assert updated.json()["status"] == "pending"
    assert updated.json()["content"] == "Привет, исправил"
    assert public.json()["total"] == 0


async def test_delete_comment_permissions_and_replies(
    client,
    register_user,
    auth_headers,
    moderator_headers,
    create_category,
    create_article,
):
    author, article = await create_published_article(
        client,
        register_user,
        auth_headers,
        create_category,
        create_article,
    )
    await register_user("reader")
    reader = await auth_headers("reader")
    await register_user("stranger")
    stranger = await auth_headers("stranger")
    moderator = await moderator_headers()

    parent = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Родитель"},
        headers=reader,
    )
    parent_id = parent.json()["id"]
    await client.post(
        f"/api/v1/comments/{parent_id}/moderate",
        json={"status": "approved"},
        headers=moderator,
    )
    reply = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Ответ", "parent_id": parent_id},
        headers=author,
    )
    reply_id = reply.json()["id"]
    await client.post(
        f"/api/v1/comments/{reply_id}/moderate",
        json={"status": "approved"},
        headers=moderator,
    )

    denied = await client.delete(
        f"/api/v1/comments/{parent_id}",
        headers=stranger,
    )
    deleted_by_article_author = await client.delete(
        f"/api/v1/comments/{parent_id}",
        headers=author,
    )
    reply_after_parent_delete = await client.get(f"/api/v1/comments/{reply_id}")

    assert denied.status_code == 403
    assert deleted_by_article_author.status_code == 204
    assert reply_after_parent_delete.status_code == 404

    own = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Мой комментарий"},
        headers=reader,
    )
    deleted_by_moderator = await client.delete(
        f"/api/v1/comments/{own.json()['id']}",
        headers=moderator,
    )
    deleted_own = await client.delete(
        f"/api/v1/comments/{own.json()['id']}",
        headers=reader,
    )

    assert deleted_by_moderator.status_code == 204
    assert deleted_own.status_code == 404


async def test_comment_pagination(
    client,
    register_user,
    auth_headers,
    moderator_headers,
    create_category,
    create_article,
):
    author, article = await create_published_article(
        client,
        register_user,
        auth_headers,
        create_category,
        create_article,
    )
    moderator = await moderator_headers()
    for index in range(3):
        created = await client.post(
            f"/api/v1/articles/{article['id']}/comments",
            json={"content": f"Комментарий {index}"},
            headers=author,
        )
        await client.post(
            f"/api/v1/comments/{created.json()['id']}/moderate",
            json={"status": "approved"},
            headers=moderator,
        )

    first = await client.get(
        f"/api/v1/articles/{article['id']}/comments",
        params={"page": 1, "size": 2},
    )
    second = await client.get(
        f"/api/v1/articles/{article['id']}/comments",
        params={"page": 2, "size": 2},
    )

    assert first.json()["total"] == 3
    assert first.json()["pages"] == 2
    assert len(first.json()["items"]) == 2
    assert len(second.json()["items"]) == 1


async def test_comment_events_are_published(
    client,
    app,
    register_user,
    auth_headers,
    create_category,
    create_article,
):
    author, article = await create_published_article(
        client,
        register_user,
        auth_headers,
        create_category,
        create_article,
    )
    pubsub = app.state.redis.pubsub()
    await pubsub.subscribe("blog:events")
    await pubsub.get_message(timeout=0.1)

    created = await client.post(
        f"/api/v1/articles/{article['id']}/comments",
        json={"content": "Событие"},
        headers=author,
    )
    message = await pubsub.get_message(
        ignore_subscribe_messages=True,
        timeout=1.0,
    )

    assert created.status_code == 201
    assert message is not None
    assert "comment.created" in message["data"]
    await pubsub.aclose()
