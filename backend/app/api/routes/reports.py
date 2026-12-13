"""Формирование отчета о ходе восстановления в формате PDF."""
from datetime import date

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import doctor_case, today
from app.core.db import get_db
from app.services.report_service import ReportService

router = APIRouter(prefix="/cases", tags=["reports"])


@router.get("/{case_id}/report.pdf")
def report(date_from: date, date_to: date, case=Depends(doctor_case), db: Session = Depends(get_db),
           d: date = Depends(today)):
    pdf = ReportService(db).build_pdf(case, date_from, date_to, d)
    name = f"report_{case.id}_{date_from.isoformat()}_{date_to.isoformat()}.pdf"
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"'})
