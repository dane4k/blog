from fastapi import APIRouter
from fastapi import status as http_status

from api.controller import category as controller
from schemas.category import CategoryRead

router = APIRouter(prefix="/categories", tags=["categories"])

# список категорий
router.add_api_route(
    "",
    controller.list_categories,
    methods=["GET"],
    response_model=list[CategoryRead],
)
# получить категорию
router.add_api_route(
    "/{category_id}",
    controller.read_category,
    methods=["GET"],
    response_model=CategoryRead,
)
# создать категорию
router.add_api_route(
    "",
    controller.create_category,
    methods=["POST"],
    response_model=CategoryRead,
    status_code=http_status.HTTP_201_CREATED,
)
# изменить категорию
router.add_api_route(
    "/{category_id}",
    controller.update_category,
    methods=["PATCH"],
    response_model=CategoryRead,
)
# удалить категорию
router.add_api_route(
    "/{category_id}",
    controller.delete_category,
    methods=["DELETE"],
    status_code=http_status.HTTP_204_NO_CONTENT,
    response_model=None,
)
