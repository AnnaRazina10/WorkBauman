"""Модуль ведения списка спортсменов и регистрации случаев восстановления (врач)."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_doctor, today
from app.core.db import get_db
from app.core.errors import NotFound, ValidationFailed
from app.core.security import generate_password, hash_password
from app.models import Athlete, User
from app.repositories import AnalysisRepository, AthleteRepository, CaseRepository, NotificationRepository, ProgramRepository, UserRepository
from app.schemas import AthleteIn, CaseIn, LinkIn
from app.services.program_service import ProgramService

router = APIRouter(tags=["athletes"])


def athlete_row(a: Athlete, db: Session, doctor_id: int) -> dict:
    case = CaseRepository(db).active_of_athlete(a.id)
    row = {"id": a.id, "full_name": a.user.full_name, "login": a.user.login, "sport": a.sport,
           "birth_date": a.birth_date.isoformat(), "case": None}
    if case and case.doctor_id == doctor_id:
        program = ProgramRepository(db).by_case(case.id)
        stage = ProgramRepository(db).current_stage(program.id) if program else None
        last = AnalysisRepository(db).last(case.id)
        unread = sum(1 for n in NotificationRepository(db).of_case(case.id) if not n.is_read)
        row["case"] = {"id": case.id, "status": case.status, "injury_name": case.injury_name,
                       "stage": f"{stage.order_no}. {stage.title}" if stage else None,
                       "adherence": None if not last or last.adherence_pct is None else float(last.adherence_pct),
                       "ready": bool(last and last.all_required_met), "unread": unread}
    return row


@router.get("/athletes")
def list_athletes(user=Depends(require_doctor), db: Session = Depends(get_db)):
    return [athlete_row(a, db, user.id) for a in AthleteRepository(db).of_doctor(user.id)]


@router.post("/athletes")
def create_athlete(data: AthleteIn, user=Depends(require_doctor), db: Session = Depends(get_db),
                   d: date = Depends(today)):
    """Создание профиля спортсмена с учетной записью; пароль показывается врачу один раз."""
    name, login = data.full_name.strip(), data.login.strip()
    if not name:
        raise ValidationFailed("Укажите ФИО спортсмена.", "full_name")
    if not login or len(login) > 64 or " " in login:
        raise ValidationFailed("Укажите логин без пробелов (до 64 символов).", "login")
    if UserRepository(db).by_login(login):
        raise ValidationFailed("Логин уже занят. Для существующей учетной записи используйте связывание.", "login")
    if not data.birth_date or data.birth_date >= d:
        raise ValidationFailed("Укажите корректную дату рождения.", "birth_date")
    if not data.sport.strip():
        raise ValidationFailed("Укажите вид спорта.", "sport")
    password = generate_password()
    u = UserRepository(db).add(User(login=login, password_hash=hash_password(password), full_name=name, role="athlete"))
    a = AthleteRepository(db).add(Athlete(user_id=u.id, birth_date=data.birth_date, sport=data.sport.strip()))
    db.commit()
    return {"athlete_id": a.id, "login": login, "password": password}


@router.post("/athletes/link")
def link_athlete(data: LinkIn, user=Depends(require_doctor), db: Session = Depends(get_db)):
    """Поиск существующей учетной записи спортсмена по логину для связывания с программой восстановления."""
    u = UserRepository(db).by_login(data.login.strip()) if data.login.strip() else None
    a = AthleteRepository(db).by_user(u.id) if u and u.role == "athlete" else None
    if not a:
        raise NotFound("Спортсмен с таким логином не найден.")
    return {"athlete_id": a.id, "full_name": u.full_name, "sport": a.sport}


@router.post("/cases")
def register_case(data: CaseIn, user=Depends(require_doctor), db: Session = Depends(get_db), d: date = Depends(today)):
    """Регистрация случая восстановления и сведений о травме: так спортсмен связывается с программой врача."""
    if not AthleteRepository(db).get(data.athlete_id):
        raise NotFound("Спортсмен не найден.")
    case = ProgramService(db).register_case(user.id, data.athlete_id, data.model_dump(), d)
    return {"case_id": case.id}
