"""Модуль автоматического анализа: показатели текущего этапа, проверка критериев и условий предупреждений,
сообщение врачу о выполнении обязательных критериев и сохранение результатов."""
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import AnalysisResult, CriterionResult, Notification, RecoveryCase, RecoveryStage
from app.repositories import (AnalysisRepository, CompletionRepository, DiaryRepository, NotificationRepository,
                              ProgramRepository)
from app.services import schedule
from app.services.analysis_engine import AnalysisEngine, Metrics

TREND_DEPTH = 10


class AnalysisService:
    def __init__(self, db: Session):
        self.db = db
        self.programs = ProgramRepository(db)
        self.diary = DiaryRepository(db)
        self.completions = CompletionRepository(db)
        self.results = AnalysisRepository(db)
        self.notifications = NotificationRepository(db)

    # ----- расчет процента выполнения -----
    def adherence(self, stages: list[RecoveryStage], d1: date, d2: date, today: date) -> tuple[float | None, int, int]:
        """Процент выполнения назначенных мероприятий за период [d1, d2] (формулы (1), (2)): P, N_вып, N_пл.
        Мероприятия текущего дня учитываются, только если их выполнение уже отмечено: день еще не закончился."""
        windows = []
        for st in stages:
            for a in st.activities:
                w = schedule.activity_window(a, st, today)
                if w:
                    windows.append(w)
        ids = [w.activity_id for w in windows]
        hi = min(d2, today - timedelta(days=1))
        planned = sum(schedule.planned_count(w, d1, hi) for w in windows)
        plan = {(w.activity_id, d) for w in windows for d in schedule.plan_dates(w, d1, hi)}
        done = len(plan & self.completions.done_dates(ids, d1, hi))
        if d1 <= today <= d2:
            today_plan = {(w.activity_id, today) for w in windows if schedule.plan_dates(w, today, today)}
            today_done = len(today_plan & self.completions.done_dates(ids, today, today))
            planned, done = planned + today_done, done + today_done
        return schedule.adherence(done, planned), done, planned

    def metrics(self, case: RecoveryCase, stage: RecoveryStage, today: date) -> Metrics:
        """Факты текущего этапа: последняя запись дневника и процент выполнения с начала этапа."""
        last = self.diary.last(case.id, TREND_DEPTH, since=stage.started_at)
        p, _, _ = self.adherence([stage], stage.started_at, today, today)
        m = Metrics(adherence=p)
        if last:
            e = last[-1]
            m.pain, m.swelling, m.well_being, m.last_entry_date = e.pain_level, e.swelling_level, e.well_being, e.entry_date
            m.series = {"pain": [x.pain_level for x in last], "swelling": [x.swelling_level for x in last],
                        "well_being": [x.well_being for x in last]}
        return m

    # ----- анализ -----
    def run(self, case: RecoveryCase, trigger: str, today: date | None = None,
            check_warnings: bool = True) -> AnalysisResult | None:
        """Проверяет критерии текущего этапа и (для новых показателей дневника) условия предупреждений,
        сохраняет результат анализа и сформированные предупреждения."""
        today = today or date.today()
        program = self.programs.by_case(case.id)
        stage = self.programs.current_stage(program.id) if program else None
        if not stage:
            return None
        criteria = self.programs.active_criteria(stage.id)
        rules = self.programs.active_rules(program.id)
        m = self.metrics(case, stage, today)
        engine = AnalysisEngine(criteria, rules)
        checks = engine.evaluate(m)
        ready = engine.stage_ready(checks)
        result = AnalysisResult(case_id=case.id, stage_id=stage.id, trigger=trigger, all_required_met=ready,
                                adherence_pct=None if m.adherence is None else Decimal(str(m.adherence)))
        result.items = [CriterionResult(criterion_id=c.criterion_id, state=c.state,
                                        actual_value=None if c.actual is None else Decimal(str(c.actual))) for c in checks]
        self.results.add(result)
        source = m.last_entry_date or today           # дата записи дневника, на которой выполнено условие
        for hit in (engine.check_rules(m) if check_warnings else []):
            if not self.notifications.exists(case.id, stage.id, "warning", hit.rule_id, source):
                self.notifications.add(Notification(case_id=case.id, stage_id=stage.id, rule_id=hit.rule_id, kind="warning",
                                                    source_date=source, actual_value=hit.actual[:60], message=hit.message[:400]))
        if ready and not self.notifications.exists(case.id, stage.id, "stage_ready", None, None):
            self.notifications.add(Notification(
                case_id=case.id, stage_id=stage.id, kind="stage_ready", source_date=today,
                message=f"Выполнены все обязательные критерии этапа «{stage.title}». Требуется решение врача о переходе."))
        return result

    def close_notifications(self, case: RecoveryCase, stage: RecoveryStage) -> None:
        """Отмечает прочитанными предупреждения и сообщения по этапу, завершенному решением врача."""
        for n in self.notifications.of_case(case.id):
            if n.stage_id == stage.id:
                n.is_read = True
