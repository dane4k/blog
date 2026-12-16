# Платформа для блогов

Бэкенд платформы для блогов.
Пользователи регистрируются, пишут статьи в категориях, сохраняют черновики, публикуют материалы, читают чужие статьи, ставят лайки и комментируют. Комментарии проходят модерацию. При создании статьи определяется ее возрастной рейтинг.

- Python 3.12
- FastAPI, uvicorn
- Pydantic 2
- SQLAlchemy 2, aiosqlite
- Alembic
- Redis
- pwdlib
- PyJWT
- pytest, pytest-asyncio, httpx, fakeredis, ruff
- Docker, docker compose

## Запуск

1) Заполнить .env

2)

```
docker compose up --build
```

- API: <http://localhost:8000>
- Swagger: <http://localhost:8000/docs>

При первом запуске применяются миграции, создаётся файл бд в blog_data, добавляет 5 дефолтных категорий и администратора

## Makefile
- `make test` - запуск pytest
- `make lint` - линт проекта с ruff
- `make check` - линт + тесты
- `make docs` - обновление сваггера в docs/openapi.json

## Тесты

```
pytest
pytest --cov=app --cov=api --cov=core --cov=db --cov=models --cov=schemas --cov=services --cov-report=term-missing
```
```
84 passed in 40.31s
TOTAL                               1735     70    96%
```

### e2e
examples/e2e/test_blog_flow.py - регистрация, публикация, лайк, комментарий, модерация, обновление, удаление статьи


## Схема базы данных

![Схема базы данных](docs/database_schema.png)

## RBAC
- reader - пользователь с правами читать, комментировать, ставить лайки на статьи
- author - пользователь с правами создавать, редактировать, публиковать и удалять свои статьи
- moderator - модератор с правами модерировать комментарии, видеть статистику статей и черновики
- admin - администратор с правами управления категориями и ролями пользователей


## Эндпоинты

Префикс - `/api/v1`

### Аутентификация

- POST `/auth/register` - регистрация пользователя
- POST `/auth/login` - вход в аккаунт
- POST `/auth/refresh` - обновление access-токена
- POST `/auth/logout` - выход из аккаунта
- POST `/auth/change-password` - смена пароля
- GET `/auth/me` - получение текущего пользователя

### Пользователи

- GET `/users/me` - получение своего профиля
- PATCH `/users/me` - изменение своего профиля
- GET `/users/{user_id}` - получение публичного профиля
- GET `/users/{user_id}/articles` - список статей пользователя

### Категории

- GET `/categories` - список категорий
- GET `/categories/{category_id}` - получение категории
- POST `/categories` - создание категории
- PATCH `/categories/{category_id}` - изменение категории
- DELETE `/categories/{category_id}` - удаление категории

### Статьи

- GET `/articles` - список опубликованных статей
- GET `/articles/my` - список своих статей
- POST `/articles` - создание статьи
- GET `/articles/{article_id}` - получение статьи
- PATCH `/articles/{article_id}` - изменение статьи
- DELETE `/articles/{article_id}` - удаление статьи
- POST `/articles/{article_id}/publish` - публикация статьи
- POST `/articles/{article_id}/like` - поставить лайк
- DELETE `/articles/{article_id}/like` - убрать лайк
- GET `/articles/{article_id}/statistics` - статистика статьи

### Комментарии

- POST `/articles/{article_id}/comments` - создание комментария
- GET `/articles/{article_id}/comments` - список комментариев статьи
- GET `/comments/moderation` - список комментариев на модерации
- GET `/comments/{comment_id}` - получение комментария
- PATCH `/comments/{comment_id}` - изменение комментария
- DELETE `/comments/{comment_id}` - удаление комментария
- POST `/comments/{comment_id}/moderate` - модерация комментария

### Администрирование

- GET `/admin/users` - список пользователей
- PATCH `/admin/users/{user_id}/role` - изменение роли пользователя
- GET `/admin/statistics` - общая статистика

## Анализ текста

При создании статьи и при изменении заголовка или текста запускается анализ текста. Он переводит текст в нижний регистр, разбивает на токены и ищет основы слов из двух словарей: положительного и отрицательного. Возрастной рейтинг делится на ограничение в 18, 16, 12, 6 или 0 лет.