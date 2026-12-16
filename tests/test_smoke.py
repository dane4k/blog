from sqlalchemy import select

from models import User


async def test_smoke_flow(client, session_factory):
    register = await client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Анна",
            "last_name": "Иванова",
            "username": "anna",
            "email": "anna@example.com",
            "password": "Password123",
        },
    )
    assert register.status_code == 201, register.text
    assert register.json()["role"] == "author"

    login = await client.post(
        "/api/v1/auth/login",
        json={"login": "anna", "password": "Password123"},
    )
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    async with session_factory() as session:
        user = await session.scalar(select(User).where(User.username == "anna"))
        assert user is not None
        from models import UserRole

        user.role = UserRole.admin
        await session.commit()

    category = await client.post(
        "/api/v1/categories",
        json={"name": "Технологии", "description": "О технологиях"},
        headers=headers,
    )
    assert category.status_code == 201, category.text
    category_id = category.json()["id"]

    article = await client.post(
        "/api/v1/articles",
        json={
            "title": "Как я делал сайт",
            "content": "Отличная статья, всё понятно.",
            "category_id": category_id,
            "status": "published",
        },
        headers=headers,
    )
    assert article.status_code == 201, article.text
    article_data = article.json()
    assert article_data["sentiment"] == "positive"
    assert article_data["views_count"] == 0

    detail = await client.get(f"/api/v1/articles/{article_data['id']}")
    assert detail.status_code == 200, detail.text
    assert detail.json()["views_count"] == 1

    comment = await client.post(
        f"/api/v1/articles/{article_data['id']}/comments",
        json={"content": "Спасибо"},
        headers=headers,
    )
    assert comment.status_code == 201, comment.text
    assert comment.json()["status"] == "pending"
