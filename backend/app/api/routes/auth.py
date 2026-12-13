"""Модуль проверки учетных данных: вход в систему по логину и паролю."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.db import get_db
from app.core.errors import AppError
from app.core.security import create_token, verify_password
from app.repositories import UserRepository
from app.schemas import LoginIn

router = APIRouter(prefix="/auth", tags=["auth"])


def user_out(user) -> dict:
    return {"id": user.id, "login": user.login, "full_name": user.full_name, "role": user.role,
            "specialization": user.specialization}


@router.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    if not data.login.strip() or not data.password:
        raise AppError("Введите логин и пароль.", status_code=422)
    user = UserRepository(db).by_login(data.login.strip())
    if not user or not verify_password(data.password, user.password_hash):
        raise AppError("Неверный логин или пароль.", status_code=401)
    if not user.is_active:
        raise AppError("Учетная запись недоступна. Обратитесь к врачу.", status_code=403)
    return {"token": create_token(user.id, user.role), "user": user_out(user)}


@router.get("/me")
def me(user=Depends(get_current_user)):
    return user_out(user)
