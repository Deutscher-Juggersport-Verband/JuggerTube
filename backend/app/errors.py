"""Einheitliches Fehlerformat: {"errors": [{"code": ..., "message": ..., "field"?: ...}]}"""

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from .schemas import ValidationFailed


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, field: str | None = None, **extra):
        super().__init__(message)
        self.status = status
        error = {"code": code, "message": message, **extra}
        if field:
            error["field"] = field
        self.errors = [error]

    @classmethod
    def many(cls, status: int, errors: list[dict]) -> "ApiError":
        exc = cls(status, errors[0]["code"], errors[0]["message"])
        exc.errors = errors
        return exc


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def api_error(exc: ApiError):
        headers = {}
        if exc.status == 429:
            headers["Retry-After"] = str(exc.errors[0]["retry_after"])
        elif exc.status == 401 and exc.errors[0]["code"] == "invalid_api_key":
            headers["WWW-Authenticate"] = "Bearer"
        return jsonify(errors=exc.errors), exc.status, headers

    @app.errorhandler(ValidationFailed)
    def validation_failed(exc: ValidationFailed):
        return jsonify(errors=exc.errors), 400

    @app.errorhandler(413)
    def too_large(exc):
        return jsonify(errors=[{"code": "file_too_large", "field": "picture",
                                "message": "File is too large"}]), 413

    @app.errorhandler(HTTPException)
    def http_error(exc: HTTPException):
        code = (exc.name or "error").lower().replace(" ", "_")
        return jsonify(errors=[{"code": code, "message": exc.description}]), exc.code
