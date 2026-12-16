import asyncio
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import Settings
from core.security import (
    TokenError,
    check_password,
    create_token,
    decode_token,
    hash_password,
)
from core.time import utc_now
from db.repositories.refresh_token import RefreshTokenRepository
from db.repositories.user import UserRepository
from models import User, UserRole
from schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    TokenPair,
)
from services.rate_limit import RateLimiter


class AuthService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        limiter: RateLimiter,
    ) -> None:
        self.session = session
        self.settings = settings
        self.limiter = limiter
        self.users = UserRepository(session)
        self.refresh_tokens = RefreshTokenRepository(session)

    async def register(self, data: RegisterRequest) -> User:
        if await self.users.get_by_username(data.username) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Пользователь с таким логином уже существует",
            )
        if await self.users.get_by_email(data.email) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Пользователь с таким email уже существует",
            )

        password_hash = await asyncio.to_thread(
            hash_password,
            data.password,
        )
        user = await self.users.create(
            first_name=data.first_name,
            last_name=data.last_name,
            username=data.username,
            email=data.email,
            password_hash=password_hash,
            role=UserRole.author,
        )
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Логин или email уже заняты",
            ) from exc

        await self.session.refresh(user)
        return user

    async def login(
        self,
        data: LoginRequest,
        client_ip: str,
    ) -> TokenPair:
        rate_key = f"login:{data.login}:{client_ip}"
        attempts = await self.limiter.incr(
            rate_key,
            self.settings.login_rate_window_seconds,
        )
        if attempts > self.settings.login_rate_limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Слишком много попыток входа. Попробуйте позже",
                headers={"Retry-After": str(self.settings.login_rate_window_seconds)},
            )

        user = await self.users.get_by_login(data.login)
        password_ok = False
        if user is not None:
            password_ok = await asyncio.to_thread(
                check_password,
                data.password,
                user.password_hash,
            )

        if user is None or not password_ok or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Неверный логин или пароль",
                headers={"WWW-Authenticate": "Bearer"},
            )

        await self.limiter.delete(rate_key)
        pair = await self._issue_tokens(user)
        await self.session.commit()
        return pair

    async def refresh(self, refresh_token: str) -> TokenPair:
        try:
            payload = decode_token(
                refresh_token,
                self.settings,
                "refresh",
            )
        except TokenError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Недействительный refresh-токен",
            ) from exc

        stored = await self.refresh_tokens.get_by_jti(payload.jti)
        if stored is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh-токен не найден",
            )

        if stored.revoked_at is not None:
            await self.refresh_tokens.revoke_all_for_user(
                stored.user_id,
                utc_now(),
            )
            await self.session.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh-токен уже использован",
            )

        if stored.expires_at <= utc_now():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Срок действия refresh-токена истёк",
            )

        user = stored.user
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Пользователь недоступен",
            )

        await self.refresh_tokens.revoke(stored, utc_now())
        pair = await self._issue_tokens(user)
        await self.session.commit()
        return pair

    async def logout(self, user_id: int, refresh_token: str) -> None:
        try:
            payload = decode_token(
                refresh_token,
                self.settings,
                "refresh",
            )
        except TokenError:
            return

        stored = await self.refresh_tokens.get_by_jti(payload.jti)
        if stored is not None and stored.user_id == user_id and stored.revoked_at is None:
            await self.refresh_tokens.revoke(stored, utc_now())
            await self.session.commit()

    async def change_password(
        self,
        user: User,
        data: ChangePasswordRequest,
    ) -> None:
        current_ok = await asyncio.to_thread(
            check_password,
            data.current_password,
            user.password_hash,
        )
        if not current_ok:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Неверный текущий пароль",
            )
        if data.current_password == data.new_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Новый пароль совпадает с текущим",
            )

        user.password_hash = await asyncio.to_thread(
            hash_password,
            data.new_password,
        )
        user.updated_at = utc_now()
        await self.refresh_tokens.revoke_all_for_user(user.id, utc_now())
        await self.session.commit()

    async def _issue_tokens(self, user: User) -> TokenPair:
        access_lifetime = timedelta(minutes=self.settings.access_token_expire_minutes)
        refresh_lifetime = timedelta(days=self.settings.refresh_token_expire_days)

        access_token, _, _ = create_token(
            subject=str(user.id),
            role=user.role.value,
            token_type="access",
            settings=self.settings,
            lifetime=access_lifetime,
        )
        refresh_token, refresh_jti, refresh_expires = create_token(
            subject=str(user.id),
            role=user.role.value,
            token_type="refresh",
            settings=self.settings,
            lifetime=refresh_lifetime,
        )
        await self.refresh_tokens.create(
            user_id=user.id,
            jti=refresh_jti,
            expires_at=refresh_expires.replace(tzinfo=None),
        )
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=int(access_lifetime.total_seconds()),
        )
