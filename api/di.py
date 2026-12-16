from typing import Annotated

from fastapi import Depends, HTTPException, Path, Request, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import Settings
from core.security import TokenError, decode_token
from db.database import get_db
from models import User, UserRole
from services.admin import AdminService
from services.article import ArticleService
from services.auth import AuthService
from services.category import CategoryService
from services.comment import CommentService
from services.event import EventProducer
from services.rate_limit import RateLimiter
from services.user import UserService

bearer_scheme = HTTPBearer(auto_error=False)


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_rate_limiter(request: Request) -> RateLimiter:
    return RateLimiter(request.app.state.redis)


def get_events(request: Request) -> EventProducer:
    return EventProducer(request.app.state.redis)


DbSession = Annotated[AsyncSession, Depends(get_db)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
RateLimiterDep = Annotated[RateLimiter, Depends(get_rate_limiter)]
EventsDep = Annotated[EventProducer, Depends(get_events)]
PositiveIntPath = Annotated[int, Path(gt=0)]


async def get_optional_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    db: DbSession,
    settings: SettingsDep,
) -> User | None:
    if credentials is None:
        return None

    try:
        payload = decode_token(
            credentials.credentials,
            settings,
            "access",
        )
    except TokenError:
        return None

    try:
        user_id = int(payload.sub)
    except ValueError:
        return None

    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        return None
    return user


OptionalUser = Annotated[
    User | None,
    Depends(get_optional_user),
]


async def get_current_user(user: OptionalUser) -> User:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуется авторизация",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: UserRole):
    async def dependency(user: CurrentUser) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав",
            )
        return user

    return dependency


AdminUser = Annotated[User, Depends(require_roles(UserRole.admin))]
ModeratorUser = Annotated[
    User,
    Depends(require_roles(UserRole.moderator, UserRole.admin)),
]
AuthorUser = Annotated[
    User,
    Depends(
        require_roles(
            UserRole.author,
            UserRole.moderator,
            UserRole.admin,
        )
    ),
]


def get_auth_service(
    db: DbSession,
    settings: SettingsDep,
    limiter: RateLimiterDep,
) -> AuthService:
    return AuthService(db, settings, limiter)


def get_user_service(db: DbSession) -> UserService:
    return UserService(db)


def get_category_service(db: DbSession) -> CategoryService:
    return CategoryService(db)


def get_article_service(db: DbSession) -> ArticleService:
    return ArticleService(db)


def get_comment_service(db: DbSession) -> CommentService:
    return CommentService(db)


def get_admin_service(db: DbSession) -> AdminService:
    return AdminService(db)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
CategoryServiceDep = Annotated[
    CategoryService,
    Depends(get_category_service),
]
ArticleServiceDep = Annotated[
    ArticleService,
    Depends(get_article_service),
]
CommentServiceDep = Annotated[
    CommentService,
    Depends(get_comment_service),
]
AdminServiceDep = Annotated[AdminService, Depends(get_admin_service)]
