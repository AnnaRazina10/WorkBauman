"""Подсистема формирования программы: случай восстановления, программа, этапы, мероприятия, критерии, условия
предупреждений, корректировка будущей части программы и подтверждение перехода на следующий этап врачом."""
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import NotFound, ValidationFailed
from app.models import (METRICS, OPERATORS, RecoveryCase, RecoveryProgram, RecoveryStage, StageActivity,
                        StageCriterion, StageTransition, WarningRule)
from app.repositories import CaseRepository, ProgramRepository
from app.services.analysis_service import AnalysisService


def _text(v, title, field, n):
    v = (v or "").strip()
    if not v:
        raise ValidationFailed(f"Укажите {title}.", field)
    if len(v) > n:
        raise ValidationFailed(f"Поле «{title}» не должно превышать {n} символов.", field)
    return v


def check_criterion(metric: str, operator: str, target) -> None:
    if metric not in METRICS:
        raise ValidationFailed("Выберите показатель критерия.", "metric")
    if operator not in OPERATORS:
        raise ValidationFailed("Выберите оператор сравнения.", "operator")
    if target is None:
        raise ValidationFailed("Укажите целевое значение.", "target_value")
    lim = 100 if metric == "adherence" else 10
    if not 0 <= float(target) <= lim:
        raise ValidationFailed(f"Целевое значение должно быть от 0 до {lim}.", "target_value")


class ProgramService:
    def __init__(self, db: Session):
        self.db = db
        self.cases = CaseRepository(db)
        self.programs = ProgramRepository(db)

    # ----- случай и программа -----
    def register_case(self, doctor_id: int, athlete_id: int, data: dict, today: date) -> RecoveryCase:
        name = _text(data.get("injury_name"), "травму", "injury_name", 150)
        injury_date, start = data.get("injury_date"), data.get("start_date")
        if not isinstance(injury_date, date):
            raise ValidationFailed("Укажите дату травмы.", "injury_date")
        if not isinstance(start, date):
            raise ValidationFailed("Укажите дату начала восстановления.", "start_date")
        if injury_date > today:
            raise ValidationFailed("Дата травмы не может быть позже текущей даты.", "injury_date")
        if start < injury_date:
            raise ValidationFailed("Дата начала восстановления не может быть раньше даты травмы.", "start_date")
        prev = self.cases.active_of_athlete(athlete_id)
        if prev and prev.status == "active":
            raise ValidationFailed("У спортсмена уже есть активный случай восстановления.", "athlete_id")
        case = self.cases.add(RecoveryCase(athlete_id=athlete_id, doctor_id=doctor_id, injury_name=name,
                                           injury_date=injury_date, start_date=start,
                                           injury_details=(data.get("injury_details") or None)))
        self.db.commit()
        return case

    def create_program(self, case: RecoveryCase, goal: str) -> RecoveryProgram:
        if self.programs.by_case(case.id):
            raise ValidationFailed("Программа для этого случая уже создана.")
        p = self.programs.add(RecoveryProgram(case_id=case.id, goal=_text(goal, "цель программы", "goal", 1000)))
        self.db.commit()
        return p

    def add_stage(self, program: RecoveryProgram, data: dict) -> RecoveryStage:
        """Новый этап добавляется в конец; первый этап программы сразу становится текущим."""
        if program.case.status != "active":
            raise ValidationFailed("Случай восстановления завершен.")
        days = data.get("planned_days")
        if not isinstance(days, int) or not 1 <= days <= 365:
            raise ValidationFailed("Плановая длительность этапа должна быть от 1 до 365 дней.", "planned_days")
        order = max((s.order_no for s in program.stages), default=0) + 1
        first = not program.stages
        st = self.programs.add(RecoveryStage(program_id=program.id, order_no=order, planned_days=days,
                                             title=_text(data.get("title"), "название этапа", "title", 150),
                                             description=(data.get("description") or None),
                                             status="current" if first else "planned",
                                             started_at=program.case.start_date if first else None))
        self.db.commit()
        self.db.refresh(program)
        return st

    def update_stage(self, stage: RecoveryStage, data: dict) -> RecoveryStage:
        if stage.status == "completed":
            raise ValidationFailed("Завершенный этап изменить нельзя: он относится к истории восстановления.")
        days = data.get("planned_days")
        if not isinstance(days, int) or not 1 <= days <= 365:
            raise ValidationFailed("Плановая длительность этапа должна быть от 1 до 365 дней.", "planned_days")
        stage.title = _text(data.get("title"), "название этапа", "title", 150)
        stage.description, stage.planned_days = data.get("description") or None, days
        self.db.commit()
        return stage

    def delete_stage(self, stage: RecoveryStage) -> None:
        if stage.status != "planned":
            raise ValidationFailed("Удалить можно только запланированный этап.")
        self.db.delete(stage)
        self.db.commit()

    # ----- мероприятия: изменение текущего этапа создает новую версию -----
    def _check_activity(self, data: dict) -> dict:
        k = data.get("periodicity_days")
        if not isinstance(k, int) or not 1 <= k <= 30:
            raise ValidationFailed("Периодичность должна быть от 1 до 30 дней.", "periodicity_days")
        return {"name": _text(data.get("name"), "название мероприятия", "name", 150), "periodicity_days": k,
                "volume": _text(data.get("volume"), "объем", "volume", 100), "comment": data.get("comment") or None}

    def add_activity(self, stage: RecoveryStage, data: dict, today: date) -> StageActivity:
        if stage.status == "completed":
            raise ValidationFailed("В завершенный этап нельзя добавить мероприятие.")
        v = self._check_activity(data)
        a = self.programs.add(StageActivity(stage_id=stage.id, valid_from=today if stage.status == "current" else None, **v))
        self.db.commit()
        return a

    def update_activity(self, a: StageActivity, data: dict, today: date) -> StageActivity:
        """Корректировка будущей части: в текущем этапе старая версия закрывается сегодняшней датой,
        новая действует с завтрашнего дня, поэтому история выполнения не удаляется."""
        stage = self.programs.stage(a.stage_id)
        if stage.status == "completed" or (a.valid_to and a.valid_to <= today):
            raise ValidationFailed("Мероприятие относится к истории восстановления и не изменяется.")
        v = self._check_activity(data)
        if stage.status == "planned":
            for k, val in v.items():
                setattr(a, k, val)
            self.db.commit()
            return a
        a.valid_to = today
        new = self.programs.add(StageActivity(stage_id=stage.id, valid_from=today + timedelta(days=1), **v))
        self.db.commit()
        return new

    def close_activity(self, a: StageActivity, today: date) -> None:
        stage = self.programs.stage(a.stage_id)
        if stage.status == "planned":
            self.db.delete(a)
        elif stage.status == "current" and not a.valid_to:
            a.valid_to = today
        else:
            raise ValidationFailed("Мероприятие относится к истории восстановления и не изменяется.")
        self.db.commit()

    # ----- критерии и условия предупреждений (база знаний) -----
    def add_criterion(self, stage: RecoveryStage, data: dict) -> StageCriterion:
        if stage.status == "completed":
            raise ValidationFailed("Критерии завершенного этапа не изменяются.")
        check_criterion(data.get("metric"), data.get("operator"), data.get("target_value"))
        c = self.programs.add(StageCriterion(stage_id=stage.id, metric=data["metric"], operator=data["operator"],
                                             target_value=Decimal(str(data["target_value"])),
                                             is_required=bool(data.get("is_required", True))))
        self._reanalyze(stage, "Изменение критериев")
        self.db.commit()
        return c

    def deactivate_criterion(self, c: StageCriterion) -> None:
        stage = self.programs.stage(c.stage_id)
        if stage.status == "completed":
            raise ValidationFailed("Критерии завершенного этапа не изменяются.")
        c.is_active = False                       # результаты прошлых проверок сохраняются
        self._reanalyze(stage, "Изменение критериев")
        self.db.commit()

    def add_rule(self, program: RecoveryProgram, data: dict) -> WarningRule:
        kind, metric = data.get("kind"), data.get("metric")
        if kind not in ("threshold", "trend"):
            raise ValidationFailed("Выберите тип условия.", "kind")
        if metric not in METRICS or metric == "adherence":
            # условия предупреждений относятся к показателям дневника состояния
            raise ValidationFailed("Выберите показатель дневника: боль, отечность или самочувствие.", "metric")
        window = data.get("window_size") or 3
        if kind == "threshold":
            check_criterion(metric, data.get("operator"), data.get("threshold"))
        elif not isinstance(window, int) or not 2 <= window <= 10:
            raise ValidationFailed("Число записей для тренда должно быть от 2 до 10.", "window_size")
        r = self.programs.add(WarningRule(program_id=program.id, kind=kind, metric=metric,
                                          operator=data.get("operator") if kind == "threshold" else None,
                                          threshold=Decimal(str(data["threshold"])) if kind == "threshold" else None,
                                          window_size=window if kind == "trend" else 3,
                                          message=_text(data.get("message"), "текст предупреждения", "message", 300)))
        self.db.commit()
        return r

    def deactivate_rule(self, r: WarningRule) -> None:
        r.is_active = False
        self.db.commit()

    def _reanalyze(self, stage: RecoveryStage, trigger: str) -> None:
        if stage.status == "current":
            program = self.db.get(RecoveryProgram, stage.program_id)
            AnalysisService(self.db).run(program.case, trigger)

    # ----- переход между этапами – только по решению врача -----
    def confirm_transition(self, case: RecoveryCase, doctor_id: int, comment: str | None, today: date) -> StageTransition:
        program = self.programs.by_case(case.id)
        stage = self.programs.current_stage(program.id) if program else None
        if not stage:
            raise NotFound("У случая нет текущего этапа.")
        if comment and len(comment) > 1000:
            raise ValidationFailed("Комментарий не должен превышать 1000 символов.", "comment")
        nxt = self.programs.next_stage(stage)
        stage.status, stage.completed_at = "completed", today
        if nxt:
            nxt.status, nxt.started_at = "current", today
        else:
            case.status = "completed"
        t = self.cases.add(StageTransition(case_id=case.id, from_stage_id=stage.id, to_stage_id=nxt.id if nxt else None,
                                           doctor_id=doctor_id, comment=(comment or None)))
        analysis = AnalysisService(self.db)
        analysis.close_notifications(case, stage)       # сообщения по завершенному этапу рассмотрены врачом
        self.db.flush()
        if nxt:
            analysis.run(case, "Переход на этап", today)
        self.db.commit()
        return t
