from fastapi import APIRouter

from api.controller import health as controller
from schemas.common import HealthStatus

router = APIRouter(tags=["health"])

# проверка состояния
router.add_api_route(
    "/health",
    controller.health_check,
    methods=["GET"],
    response_model=HealthStatus,
)
