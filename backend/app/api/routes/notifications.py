"""Предупреждения и сообщения врачу, сформированные автоматическим анализом."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_doctor
from app.api.views import notification_view
from app.core.db import get_db
from app.core.errors import NotFound
from app.repositories import NotificationRepository

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
def list_notifications(unread: bool = False, user=Depends(require_doctor), db: Session = Depends(get_db)):
    return [notification_view(n) for n in NotificationRepository(db).of_doctor(user.id, unread)]


@router.post("/{notification_id}/read")
def mark_read(notification_id: int, user=Depends(require_doctor), db: Session = Depends(get_db)):
    n = NotificationRepository(db).get(notification_id)
    if not n or n.case.doctor_id != user.id:
        raise NotFound("Сообщение не найдено.")
    n.is_read = True
    db.commit()
    return {"ok": True}
