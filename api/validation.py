from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def _error_message(error: dict[str, Any]) -> str:
    error_type = error["type"]
    if error_type == "missing":
        return "Обязательное поле"
    if error_type == "string_type":
        return "Ожидается строка"
    if error_type == "string_too_short":
        return "Слишком короткое значение"
    if error_type == "string_too_long":
        return "Слишком длинное значение"
    if error_type == "string_pattern_mismatch":
        return "Значение не соответствует формату"
    if error_type in ("int_parsing", "int_type"):
        return "Ожидается целое число"
    if error_type == "int_less_than_equal":
        return "Слишком большое число"
    if error_type == "int_greater_than_equal":
        return "Слишком маленькое число"
    if error_type == "float_parsing":
        return "Ожидается число"
    if error_type in ("datetime_parsing", "datetime_from_date_parsing"):
        return "Некорректная дата"
    if error_type in ("enum", "literal_error"):
        return "Недопустимое значение"
    if error_type == "json_invalid":
        return "Некорректный JSON"
    if error_type == "model_attributes_type":
        return "Ожидается объект"
    if error_type == "value_error":
        text = error["msg"]
        if text.startswith("Value error, "):
            return text.removeprefix("Value error, ")
        if "email" in text.lower():
            return "Некорректный email"
    return "Некорректное значение"


def register_validation_handler(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "detail": [
                    {
                        "loc": list(error["loc"]),
                        "msg": _error_message(error),
                        "type": error["type"],
                    }
                    for error in exc.errors()
                ]
            },
        )
