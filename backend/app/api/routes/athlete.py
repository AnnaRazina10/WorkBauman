"""Запросы спортсмена: текущий случай и этап, план на день, выполнение мероприятий, дневник, ход восстановления."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import athlete_case, today
from app.api.views import analysis_view, case_view, diary_view, progress_view
from app.core.db import get_db
from app.repositories import AnalysisRepository, DiaryRepository, ProgramRepository
from app.schemas import CompletionIn, DiaryIn
from app.services.monitoring_service import MonitoringService

router = APIRouter(prefix="/me", tags=["athlete"])


@router.get("/case")
def my_case(case=Depends(athlete_case), db: Session = Depends(get_db), d: date = Depends(today)):
    return case_view(case, ProgramRepository(db).by_case(case.id), d, AnalysisRepository(db).last(case.id))


@router.get("/today")
def my_today(case=Depends(athlete_case), db: Session = Depends(get_db), d: date = Depends(today)):
    plan = MonitoringService(db).today_plan(case, d)
    return [{"activity_id": p["activity"].id, "name": p["activity"].name, "volume": p["activity"].volume,
             "comment": p["activity"].comment, "plan_date": p["plan_date"].isoformat(), "done": p["done"],
             "completed_at": p["completed_at"].isoformat() if p["completed_at"] else None} for p in plan]


@router.post("/completions")
def complete(data: CompletionIn, case=Depends(athlete_case), db: Session = Depends(get_db), d: date = Depends(today)):
    result = MonitoringService(db).register_completion(case, data.activity_id, data.plan_date, data.comment, d)
    return {"analysis": analysis_view(result)}


@router.get("/diary")
def my_diary(case=Depends(athlete_case), db: Session = Depends(get_db)):
    return [diary_view(e) for e in reversed(DiaryRepository(db).history(case.id))]


@router.post("/diary")
def write_diary(data: DiaryIn, case=Depends(athlete_case), db: Session = Depends(get_db), d: date = Depends(today)):
    entry, result = MonitoringService(db).save_diary(case, data.model_dump(), d)
    return {"entry": diary_view(entry), "analysis": analysis_view(result)}


@router.get("/progress")
def my_progress(date_from: date, date_to: date, case=Depends(athlete_case), db: Session = Depends(get_db),
                d: date = Depends(today)):
    return progress_view(MonitoringService(db).progress(case, date_from, date_to, d))
