"""Прикладные ошибки. Пользователю передается понятное сообщение без технических подробностей."""


class AppError(Exception):
    status_code = 400

    def __init__(self, message: str, field: str | None = None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.field = field
        if status_code:
            self.status_code = status_code


class ValidationFailed(AppError):
    status_code = 422


class NotFound(AppError):
    status_code = 404


class Forbidden(AppError):
    status_code = 403
