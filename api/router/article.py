from fastapi import APIRouter
from fastapi import status as http_status

from api.controller import article as controller
from schemas.article import (
    ArticleListRead,
    ArticleRead,
    ArticleStats,
    LikeStatus,
)
from schemas.common import Page

router = APIRouter(prefix="/articles", tags=["articles"])

# список статей
router.add_api_route(
    "",
    controller.list_articles,
    methods=["GET"],
    response_model=Page[ArticleListRead],
)
# мои статьи
router.add_api_route(
    "/my",
    controller.list_my_articles,
    methods=["GET"],
    response_model=Page[ArticleListRead],
)
# создать статью
router.add_api_route(
    "",
    controller.create_article,
    methods=["POST"],
    response_model=ArticleRead,
    status_code=http_status.HTTP_201_CREATED,
)
# получить статью
router.add_api_route(
    "/{article_id}",
    controller.read_article,
    methods=["GET"],
    response_model=ArticleRead,
)
# изменить статью
router.add_api_route(
    "/{article_id}",
    controller.update_article,
    methods=["PATCH"],
    response_model=ArticleRead,
)
# удалить статью
router.add_api_route(
    "/{article_id}",
    controller.delete_article,
    methods=["DELETE"],
    status_code=http_status.HTTP_204_NO_CONTENT,
    response_model=None,
)
# опубликовать статью
router.add_api_route(
    "/{article_id}/publish",
    controller.publish_article,
    methods=["POST"],
    response_model=ArticleRead,
)
# поставить лайк
router.add_api_route(
    "/{article_id}/like",
    controller.like_article,
    methods=["POST"],
    response_model=LikeStatus,
)
# убрать лайк
router.add_api_route(
    "/{article_id}/like",
    controller.unlike_article,
    methods=["DELETE"],
    response_model=LikeStatus,
)
# статистика статьи
router.add_api_route(
    "/{article_id}/statistics",
    controller.read_article_statistics,
    methods=["GET"],
    response_model=ArticleStats,
)
