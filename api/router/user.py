from fastapi import APIRouter

from api.controller import user as controller
from schemas.article import ArticleListRead
from schemas.common import Page
from schemas.user import UserMe, UserRead

router = APIRouter(prefix="/users", tags=["users"])

# получить профиль
router.add_api_route(
    "/me",
    controller.read_me,
    methods=["GET"],
    response_model=UserMe,
)
# изменить профиль
router.add_api_route(
    "/me",
    controller.update_me,
    methods=["PATCH"],
    response_model=UserMe,
)
# получить пользователя
router.add_api_route(
    "/{user_id}",
    controller.read_user,
    methods=["GET"],
    response_model=UserRead,
)
# статьи пользователя
router.add_api_route(
    "/{user_id}/articles",
    controller.list_user_articles,
    methods=["GET"],
    response_model=Page[ArticleListRead],
)
