from dataclasses import replace
from datetime import timedelta

import pytest

from core.security import (
    TokenError,
    check_password,
    create_token,
    decode_token,
    hash_password,
)


def test_password_hash_is_salted(test_settings):
    first = hash_password("Password123")
    second = hash_password("Password123")

    assert first != second
    assert "Password123" not in first
    assert check_password("Password123", first)
    assert check_password("Password123", second)
    assert not check_password("Wrong123", first)


def test_verify_unknown_hash_returns_false():
    assert not check_password("Password123", "not-a-hash")


def test_access_token_roundtrip(test_settings):
    token, jti, _ = create_token(
        subject="42",
        role="author",
        token_type="access",
        settings=test_settings,
        lifetime=timedelta(minutes=5),
    )

    payload = decode_token(token, test_settings, "access")

    assert payload.sub == "42"
    assert payload.role == "author"
    assert payload.type == "access"
    assert payload.jti == jti
    assert payload.exp > payload.iat


def test_token_type_mismatch_is_rejected(test_settings):
    token, _, _ = create_token(
        subject="42",
        role="author",
        token_type="refresh",
        settings=test_settings,
        lifetime=timedelta(minutes=5),
    )

    with pytest.raises(TokenError):
        decode_token(token, test_settings, "access")


def test_expired_token_is_rejected(test_settings):
    token, _, _ = create_token(
        subject="42",
        role="author",
        token_type="access",
        settings=test_settings,
        lifetime=timedelta(seconds=-1),
    )

    with pytest.raises(TokenError):
        decode_token(token, test_settings, "access")


def test_token_signed_with_other_key_is_rejected(test_settings):
    other_settings = replace(
        test_settings,
        jwt_secret_key="another-secret-key-with-enough-length-32",
    )
    token, _, _ = create_token(
        subject="42",
        role="author",
        token_type="access",
        settings=other_settings,
        lifetime=timedelta(minutes=5),
    )

    with pytest.raises(TokenError):
        decode_token(token, test_settings, "access")


def test_malformed_token_is_rejected(test_settings):
    with pytest.raises(TokenError):
        decode_token("not-a-jwt", test_settings, "access")
