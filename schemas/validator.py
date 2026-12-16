import re


def non_empty_text(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Значение не может быть пустым")
    return value


def optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def optional_non_empty_text(value: str | None) -> str | None:
    if value is None:
        return None
    return non_empty_text(value)


def validate_password_strength(value: str) -> str:
    if not re.search(r"[A-Za-zА-Яа-яЁё]", value):
        raise ValueError("Пароль должен содержать хотя бы одну букву")
    if not re.search(r"\d", value):
        raise ValueError("Пароль должен содержать хотя бы одну цифру")
    return value
