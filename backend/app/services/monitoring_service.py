"""Подсистема мониторинга состояния: план на день, регистрация выполнения мероприятий, дневник состояния
и ход восстановления. После каждого сохранения выполняется автоматический анализ."""
from datetime import date

from sqlalchemy.orm import Session

from app.core.errors import ValidationFailed
from app.models import ActivityCompletion, DiaryEntry, RecoveryCase
from app.repositories import CompletionRepository, DiaryRepository, ProgramRepository
from app.services import schedule
from app.services.analysis_service import AnalysisService

SCALES = {"pain_level": "уровень боли", "swelling_level": "уровень отечности", "well_being": "общее самочувствие"}


def validate_diary(data: dict, case: RecoveryCase, today: date) -> None:
    """Контроль вводимой информации: обязательные поля, шкалы от 0 до 10, корректная дата."""
    for key, title in SCALES.items():
        v = data.get(key)
        if v is None or v == "":
            raise ValidationFailed(f"Укажите {title}.", key)
        if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= 10:
            raise ValidationFailed(f"Значение «{title}» должно быть целым числом от 0 до 10.", key)
    d = data.get("entry_date")
    if not isinstance(d, date):
        raise ValidationFailed("Укажите дату записи.", "entry_date")
    if d > today:
        raise ValidationFailed("Дата записи не может быть позже текущей даты.", "entry_date")
    if d < case.start_date:
        raise ValidationFailed("Дата записи не может быть раньше начала восстановления.", "entry_date")
    if len(data.get("comment") or "") > 1000:
        raise ValidationFailed("Комментарий не должен превышать 1000 символов.", "comment")


class MonitoringService:
    def __init__(self, db: Session):
        self.db = db
        self.programs = ProgramRepository(db)
        self.diary = DiaryRepository(db)
        self.completions = CompletionRepository(db)
        self.analysis = AnalysisService(db)

    def current_stage(self, case: RecoveryCase):
        program = self.programs.by_case(case.id)
        return (program, self.programs.current_stage(program.id)) if program else (None, None)

    def today_plan(self, case: RecoveryCase, today: date) -> list[dict]:
        """Мероприятия текущего этапа, запланированные на дату today, с отметкой о выполнении."""
        _, stage = self.current_stage(case)
        if not stage:
            return []
        out = []
        for a in stage.activities:
            w = schedule.activity_window(a, stage, today)
            if w and today in schedule.plan_dates(w, today, today):
                c = self.completions.get(a.id, today)
                out.append({"activity": a, "plan_date": today, "done": c is not None,
                            "completed_at": c.completed_at if c else None})
        return out

    def register_completion(self, case: RecoveryCase, activity_id: int, plan_date: date, comment: str | None,
                            today: date):
        """Регистрация выполнения назначенного мероприятия на запланированную дату."""
        _, stage = self.current_stage(case)
        a = self.programs.activity(activity_id)
        if not stage or not a or a.stage_id != stage.id:
            raise ValidationFailed("Мероприятие не относится к текущему этапу.", "activity_id")
        if plan_date > today:
            raise ValidationFailed("Нельзя отметить выполнение мероприятия, запланированного на будущую дату.", "plan_date")
        w = schedule.activity_window(a, stage, today)
        if not w or plan_date not in schedule.plan_dates(w, plan_date, plan_date):
            raise ValidationFailed("На выбранную дату мероприятие не запланировано.", "plan_date")
        if self.completions.get(a.id, plan_date):
            raise ValidationFailed("Выполнение мероприятия на эту дату уже отмечено.", "plan_date")
        self.completions.add(ActivityCompletion(activity_id=a.id, plan_date=plan_date, comment=(comment or None)))
        result = self.analysis.run(case, "Выполнение мероприятия", today, check_warnings=False)
        self.db.commit()
        return result

    def save_diary(self, case: RecoveryCase, data: dict, today: date):
        """Ведение дневника состояния: одна запись на дату, повторное сохранение обновляет запись."""
        validate_diary(data, case, today)
        e = self.diary.on_date(case.id, data["entry_date"])
        if e is None:
            e = self.diary.add(DiaryEntry(case_id=case.id, entry_date=data["entry_date"], pain_level=data["pain_level"],
                                          swelling_level=data["swelling_level"], well_being=data["well_being"],
                                          comment=(data.get("comment") or None)))
        else:
            e.pain_level, e.swelling_level, e.well_being = data["pain_level"], data["swelling_level"], data["well_being"]
            e.comment = data.get("comment") or None
        result = self.analysis.run(case, "Запись дневника", today)
        self.db.commit()
        return e, result

    def progress(self, case: RecoveryCase, d1: date, d2: date, today: date) -> dict:
        """Ход восстановления за период: процент выполнения, дневник, история выполнения и этапов."""
        if d1 > d2:
            raise ValidationFailed("Дата начала периода не может быть позже даты окончания.", "date_from")
        program = self.programs.by_case(case.id)
        stages = program.stages if program else []
        p, done, planned = self.analysis.adherence(stages, d1, d2, today)
        ids = [a.id for st in stages for a in st.activities]
        return {"adherence": p, "done": done, "planned": planned,
                "diary": self.diary.history(case.id, d1, d2),
                "completions": self.completions.history(ids, d1, d2),
                "transitions": self.programs.transitions(case.id), "stages": stages}
