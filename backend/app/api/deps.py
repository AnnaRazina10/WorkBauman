"""Модуль контроля доступа по ролям: проверка токена и роли пользователя для каждого запроса."""
from datetime import date

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.errors import AppError, Forbidden, NotFound
from app.core.security import decode_token
from app.models import RecoveryCase, User
from app.repositories import AthleteRepository, CaseRepository, UserRepository


def get_current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
    """Проверяет токен доступа из заголовка Authorization: Bearer <token>."""
    if not authorization or not authorization.startswith("Bearer "):
        raise AppError("Требуется вход в систему.", status_code=401)
    try:
        payload = decode_token(authorization.removeprefix("Bearer "))
    except Exception:
        raise AppError("Сеанс работы истек. Войдите в систему повторно.", status_code=401)
    user = UserRepository(db).get(int(payload["sub"]))
    if not user or not user.is_active:
        raise AppError("Учетная запись недоступна.", status_code=401)
    return user


def require_role(role: str):
    """Пропускает запрос только пользователю с указанной ролью."""
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role != role:
            raise Forbidden("Недостаточно прав для выполнения операции.")
        return user
    return checker


require_doctor = require_role("doctor")
require_athlete = require_role("athlete")


def athlete_case(user: User = Depends(require_athlete), db: Session = Depends(get_db)) -> RecoveryCase:
    """Текущий (последний) случай восстановления спортсмена."""
    athlete = AthleteRepository(db).by_user(user.id)
    case = CaseRepository(db).active_of_athlete(athlete.id) if athlete else None
    if not case:
        raise NotFound("Случай восстановления еще не зарегистрирован врачом.")
    return case


def doctor_case(case_id: int, user: User = Depends(require_doctor), db: Session = Depends(get_db)) -> RecoveryCase:
    """Случай восстановления, который ведет текущий врач."""
    case = CaseRepository(db).get(case_id)
    if not case:
        raise NotFound("Случай восстановления не найден.")
    if case.doctor_id != user.id:
        raise Forbidden("Недостаточно прав для выполнения операции.")
    return case


def today() -> date:
    return date.today()
