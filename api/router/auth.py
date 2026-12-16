from fastapi import APIRouter
from fastapi import status as http_status

from api.controller import auth as controller
from schemas.auth import TokenPair
from schemas.user import UserMe

router = APIRouter(prefix="/auth", tags=["auth"])

# регистрация
router.add_api_route(
    "/register",
    controller.register,
    methods=["POST"],
    response_model=UserMe,
    status_code=http_status.HTTP_201_CREATED,
)
# вход
router.add_api_route(
    "/login",
    controller.login,
    methods=["POST"],
    response_model=TokenPair,
)
# обновить токен
router.add_api_route(
    "/refresh",
    controller.refresh,
    methods=["POST"],
    response_model=TokenPair,
)
# выход
router.add_api_route(
    "/logout",
    controller.logout,
    methods=["POST"],
    status_code=http_status.HTTP_204_NO_CONTENT,
    response_model=None,
)
# сменить пароль
router.add_api_route(
    "/change-password",
    controller.change_password,
    methods=["POST"],
    status_code=http_status.HTTP_204_NO_CONTENT,
    response_model=None,
)
# текущий пользователь
router.add_api_route(
    "/me",
    controller.me,
    methods=["GET"],
    response_model=UserMe,
)
