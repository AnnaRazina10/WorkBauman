"""Модуль маршрутизации и обработки ошибок: точка входа серверной части (FastAPI)."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.routes import athlete, athletes, auth, cases, notifications, programs, reports
from app.core.errors import AppError

app = FastAPI(title="Recovery Path API", root_path="/api")
log = logging.getLogger("recovery")

for module in (auth, athlete, athletes, cases, programs, notifications, reports):
    app.include_router(module.router)


@app.exception_handler(AppError)
async def app_error(_: Request, exc: AppError):
    return JSONResponse({"detail": exc.message, "field": exc.field}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    field = str(exc.errors()[0]["loc"][-1]) if exc.errors() else None
    return JSONResponse({"detail": "Проверьте правильность введенных значений.", "field": field}, status_code=422)


@app.exception_handler(Exception)
async def server_error(_: Request, exc: Exception):
    log.exception("Ошибка сервера")
    return JSONResponse({"detail": "Внутренняя ошибка сервера. Повторите попытку позже."}, status_code=500)


@app.get("/health")
def health():
    return {"status": "ok"}
