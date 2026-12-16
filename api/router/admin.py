from fastapi import APIRouter

from api.controller import admin as controller
from schemas.common import Page
from schemas.user import AdminStats, UserAdminRead

router = APIRouter(prefix="/admin", tags=["admin"])

# список пользователей
router.add_api_route(
    "/users",
    controller.list_users,
    methods=["GET"],
    response_model=Page[UserAdminRead],
)
# изменить роль
router.add_api_route(
    "/users/{user_id}/role",
    controller.change_user_role,
    methods=["PATCH"],
    response_model=UserAdminRead,
)
# общая статистика
router.add_api_route(
    "/statistics",
    controller.read_statistics,
    methods=["GET"],
    response_model=AdminStats,
)
