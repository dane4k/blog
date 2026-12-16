from fastapi import APIRouter

from api.router import (
    admin,
    article,
    auth,
    category,
    comment,
    health,
    user,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(user.router)
api_router.include_router(category.router)
api_router.include_router(article.router)
api_router.include_router(comment.router)
api_router.include_router(admin.router)

health_router = health.router

__all__ = ["api_router", "health_router"]
