"""Ход восстановления спортсмена для врача, автоматическая проверка по запросу и подтверждение перехода."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import doctor_case, today
from app.api.views import analysis_view, case_view, notification_view, progress_view
from app.core.db import get_db
from app.repositories import AnalysisRepository, NotificationRepository, ProgramRepository
from app.schemas import ProgramIn, TransitionIn
from app.services.analysis_service import AnalysisService
from app.services.monitoring_service import MonitoringService
from app.services.program_service import ProgramService

router = APIRouter(prefix="/cases", tags=["cases"])


@router.get("/{case_id}")
def get_case(case=Depends(doctor_case), db: Session = Depends(get_db), d: date = Depends(today)):
    out = case_view(case, ProgramRepository(db).by_case(case.id), d, AnalysisRepository(db).last(case.id))
    out["notifications"] = [notification_view(n) for n in NotificationRepository(db).of_case(case.id)]
    return out


@router.get("/{case_id}/progress")
def case_progress(date_from: date, date_to: date, case=Depends(doctor_case), db: Session = Depends(get_db),
                  d: date = Depends(today)):
    return progress_view(MonitoringService(db).progress(case, date_from, date_to, d))


@router.post("/{case_id}/analyze")
def analyze(case=Depends(doctor_case), db: Session = Depends(get_db), d: date = Depends(today)):
    result = AnalysisService(db).run(case, "Проверка по запросу врача", d)
    db.commit()
    return {"analysis": analysis_view(result)}


@router.post("/{case_id}/program")
def create_program(data: ProgramIn, case=Depends(doctor_case), db: Session = Depends(get_db)):
    return {"program_id": ProgramService(db).create_program(case, data.goal).id}


@router.post("/{case_id}/transition")
def transition(data: TransitionIn, case=Depends(doctor_case), db: Session = Depends(get_db), d: date = Depends(today)):
    t = ProgramService(db).confirm_transition(case, case.doctor_id, data.comment, d)
    return {"transition_id": t.id, "case_status": case.status}
