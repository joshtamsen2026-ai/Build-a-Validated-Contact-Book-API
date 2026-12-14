"""Error handling shared by the whole app."""

import math
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def _replace_non_finite_floats(value: Any) -> Any:
    """Turn inf, -inf and nan, which JSON can't represent, into strings."""
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {key: _replace_non_finite_floats(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace_non_finite_floats(item) for item in value]
    return value


def add_error_handlers(app: FastAPI) -> None:
    """Register the app's exception handlers."""

    @app.exception_handler(RequestValidationError)
    async def request_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Return FastAPI's usual 422 body, made safe for non-finite numbers.

        Python's JSON parser accepts NaN and Infinity and turns 1e400 into inf.
        FastAPI's default handler echoes the rejected input back, and rendering
        a non-finite float as JSON raises, so the client would get a 500.
        """
        errors = _replace_non_finite_floats(jsonable_encoder(exc.errors()))
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": errors},
        )
