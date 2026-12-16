from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from core.config import Settings

password_hash = PasswordHash.recommended()


class TokenError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class TokenPayload:
    sub: str
    role: str
    type: str
    jti: str
    iat: int
    exp: int


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def check_password(password: str, hashed_password: str) -> bool:
    try:
        return password_hash.verify(password, hashed_password)
    except UnknownHashError:
        return False


def create_token(
    subject: str,
    role: str,
    token_type: str,
    settings: Settings,
    lifetime: timedelta,
) -> tuple[str, str, datetime]:
    now = datetime.now(UTC)
    expires_at = now + lifetime
    jti = str(uuid4())
    payload = {
        "sub": subject,
        "role": role,
        "type": token_type,
        "jti": jti,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": now,
        "exp": expires_at,
    }
    token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    return token, jti, expires_at


def decode_token(
    token: str,
    settings: Settings,
    expected_type: str,
) -> TokenPayload:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
            options={"require": ["sub", "type", "jti", "iat", "exp"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenError("Недействительный токен") from exc

    if payload.get("type") != expected_type:
        raise TokenError("Неверный тип токена")

    try:
        return TokenPayload(
            sub=str(payload["sub"]),
            role=str(payload.get("role", "")),
            type=str(payload["type"]),
            jti=str(payload["jti"]),
            iat=int(payload["iat"]),
            exp=int(payload["exp"]),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise TokenError("Некорректное содержимое токена") from exc
