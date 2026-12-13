"""Редактирование программы врачом: этапы, мероприятия, критерии и условия предупреждений."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_doctor, today
from app.core.db import get_db
from app.core.errors import Forbidden, NotFound
from app.models import RecoveryProgram
from app.repositories import ProgramRepository
from app.schemas import ActivityIn, CriterionIn, RuleIn, StageIn
from app.services.program_service import ProgramService

router = APIRouter(tags=["programs"])


def own_program(program_id: int, user, db) -> RecoveryProgram:
    p = db.get(RecoveryProgram, program_id)
    if not p:
        raise NotFound("Программа не найдена.")
    if p.case.doctor_id != user.id:
        raise Forbidden("Недостаточно прав для выполнения операции.")
    return p


def own_stage(stage_id: int, user, db):
    s = ProgramRepository(db).stage(stage_id)
    if not s:
        raise NotFound("Этап не найден.")
    own_program(s.program_id, user, db)
    return s


@router.post("/programs/{program_id}/stages")
def add_stage(program_id: int, data: StageIn, user=Depends(require_doctor), db: Session = Depends(get_db)):
    return {"stage_id": ProgramService(db).add_stage(own_program(program_id, user, db), data.model_dump()).id}


@router.put("/stages/{stage_id}")
def update_stage(stage_id: int, data: StageIn, user=Depends(require_doctor), db: Session = Depends(get_db)):
    ProgramService(db).update_stage(own_stage(stage_id, user, db), data.model_dump())
    return {"ok": True}


@router.delete("/stages/{stage_id}")
def delete_stage(stage_id: int, user=Depends(require_doctor), db: Session = Depends(get_db)):
    ProgramService(db).delete_stage(own_stage(stage_id, user, db))
    return {"ok": True}


@router.post("/stages/{stage_id}/activities")
def add_activity(stage_id: int, data: ActivityIn, user=Depends(require_doctor), db: Session = Depends(get_db),
                 d: date = Depends(today)):
    return {"activity_id": ProgramService(db).add_activity(own_stage(stage_id, user, db), data.model_dump(), d).id}


@router.put("/activities/{activity_id}")
def update_activity(activity_id: int, data: ActivityIn, user=Depends(require_doctor), db: Session = Depends(get_db),
                    d: date = Depends(today)):
    a = ProgramRepository(db).activity(activity_id)
    if not a:
        raise NotFound("Мероприятие не найдено.")
    own_stage(a.stage_id, user, db)
    return {"activity_id": ProgramService(db).update_activity(a, data.model_dump(), d).id}


@router.delete("/activities/{activity_id}")
def close_activity(activity_id: int, user=Depends(require_doctor), db: Session = Depends(get_db),
                   d: date = Depends(today)):
    a = ProgramRepository(db).activity(activity_id)
    if not a:
        raise NotFound("Мероприятие не найдено.")
    own_stage(a.stage_id, user, db)
    ProgramService(db).close_activity(a, d)
    return {"ok": True}


@router.post("/stages/{stage_id}/criteria")
def add_criterion(stage_id: int, data: CriterionIn, user=Depends(require_doctor), db: Session = Depends(get_db)):
    return {"criterion_id": ProgramService(db).add_criterion(own_stage(stage_id, user, db), data.model_dump()).id}


@router.delete("/criteria/{criterion_id}")
def delete_criterion(criterion_id: int, user=Depends(require_doctor), db: Session = Depends(get_db)):
    c = ProgramRepository(db).criterion(criterion_id)
    if not c:
        raise NotFound("Критерий не найден.")
    own_stage(c.stage_id, user, db)
    ProgramService(db).deactivate_criterion(c)
    return {"ok": True}


@router.post("/programs/{program_id}/rules")
def add_rule(program_id: int, data: RuleIn, user=Depends(require_doctor), db: Session = Depends(get_db)):
    return {"rule_id": ProgramService(db).add_rule(own_program(program_id, user, db), data.model_dump()).id}


@router.delete("/rules/{rule_id}")
def delete_rule(rule_id: int, user=Depends(require_doctor), db: Session = Depends(get_db)):
    r = ProgramRepository(db).rule(rule_id)
    if not r:
        raise NotFound("Условие не найдено.")
    own_program(r.program_id, user, db)
    ProgramService(db).deactivate_rule(r)
    return {"ok": True}
