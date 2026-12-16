from fastapi import APIRouter
from fastapi import status as http_status

from api.controller import comment as controller
from schemas.comment import CommentRead
from schemas.common import Page

router = APIRouter(tags=["comments"])

# добавить комментарий
router.add_api_route(
    "/articles/{article_id}/comments",
    controller.create_comment,
    methods=["POST"],
    response_model=CommentRead,
    status_code=http_status.HTTP_201_CREATED,
)
# комментарии статьи
router.add_api_route(
    "/articles/{article_id}/comments",
    controller.list_comments,
    methods=["GET"],
    response_model=Page[CommentRead],
)
# комментарии на модерации
router.add_api_route(
    "/comments/moderation",
    controller.list_moderation,
    methods=["GET"],
    response_model=Page[CommentRead],
)
# получить комментарий
router.add_api_route(
    "/comments/{comment_id}",
    controller.read_comment,
    methods=["GET"],
    response_model=CommentRead,
)
# изменить комментарий
router.add_api_route(
    "/comments/{comment_id}",
    controller.update_comment,
    methods=["PATCH"],
    response_model=CommentRead,
)
# удалить комментарий
router.add_api_route(
    "/comments/{comment_id}",
    controller.delete_comment,
    methods=["DELETE"],
    status_code=http_status.HTTP_204_NO_CONTENT,
    response_model=None,
)
# модерировать комментарий
router.add_api_route(
    "/comments/{comment_id}/moderate",
    controller.moderate_comment,
    methods=["POST"],
    response_model=CommentRead,
)
