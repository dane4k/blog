from fastapi import Request

from api.di import AuthServiceDep, CurrentUser
from models import User
from schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
)


async def register(
    data: RegisterRequest,
    service: AuthServiceDep,
) -> User:
    return await service.register(data)


async def login(
    data: LoginRequest,
    request: Request,
    service: AuthServiceDep,
) -> TokenPair:
    client_ip = request.client.host if request.client else "unknown"
    return await service.login(data, client_ip)


async def refresh(
    data: RefreshRequest,
    service: AuthServiceDep,
) -> TokenPair:
    return await service.refresh(data.refresh_token)


async def logout(
    data: LogoutRequest,
    user: CurrentUser,
    service: AuthServiceDep,
) -> None:
    await service.logout(user.id, data.refresh_token)


async def change_password(
    data: ChangePasswordRequest,
    user: CurrentUser,
    service: AuthServiceDep,
) -> None:
    await service.change_password(user, data)


async def me(user: CurrentUser) -> User:
    return user
