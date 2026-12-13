"""Модуль репозиториев: доступ к таблицам базы данных. Бизнес-логики здесь нет – только запросы."""
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (ActivityCompletion, AnalysisResult, Athlete, DiaryEntry, Notification, RecoveryCase,
                        RecoveryProgram, RecoveryStage, StageActivity, StageCriterion, StageTransition, User, WarningRule)


class BaseRepository:
    """Общий предок репозиториев: хранит сеанс работы с базой данных."""

    def __init__(self, db: Session):
        self.db = db

    def add(self, obj):
        self.db.add(obj)
        self.db.flush()
        return obj


class UserRepository(BaseRepository):
    def get(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def by_login(self, login: str) -> User | None:
        return self.db.scalar(select(User).where(func.lower(User.login) == login.lower()))


class AthleteRepository(BaseRepository):
    def get(self, athlete_id: int) -> Athlete | None:
        return self.db.get(Athlete, athlete_id)

    def by_user(self, user_id: int) -> Athlete | None:
        return self.db.scalar(select(Athlete).where(Athlete.user_id == user_id))

    def of_doctor(self, doctor_id: int) -> list[Athlete]:
        """Спортсмены, программы которых ведет врач (есть хотя бы один случай восстановления)."""
        q = (select(Athlete).join(RecoveryCase, RecoveryCase.athlete_id == Athlete.id)
             .where(RecoveryCase.doctor_id == doctor_id).distinct())
        return sorted(self.db.scalars(q).unique().all(), key=lambda a: a.user.full_name)


class CaseRepository(BaseRepository):
    def get(self, case_id: int) -> RecoveryCase | None:
        return self.db.get(RecoveryCase, case_id)

    def active_of_athlete(self, athlete_id: int) -> RecoveryCase | None:
        return self.db.scalar(select(RecoveryCase).where(RecoveryCase.athlete_id == athlete_id)
                              .order_by(RecoveryCase.status, RecoveryCase.start_date.desc()).limit(1))

    def of_doctor(self, doctor_id: int) -> list[RecoveryCase]:
        return list(self.db.scalars(select(RecoveryCase).where(RecoveryCase.doctor_id == doctor_id)
                                    .order_by(RecoveryCase.start_date.desc())))


class ProgramRepository(BaseRepository):
    """Программа, этапы, мероприятия, критерии и условия предупреждений."""

    def by_case(self, case_id: int) -> RecoveryProgram | None:
        return self.db.scalar(select(RecoveryProgram).where(RecoveryProgram.case_id == case_id))

    def stage(self, stage_id: int) -> RecoveryStage | None:
        return self.db.get(RecoveryStage, stage_id)

    def current_stage(self, program_id: int) -> RecoveryStage | None:
        return self.db.scalar(select(RecoveryStage).where(RecoveryStage.program_id == program_id,
                                                          RecoveryStage.status == "current"))

    def next_stage(self, stage: RecoveryStage) -> RecoveryStage | None:
        return self.db.scalar(select(RecoveryStage).where(RecoveryStage.program_id == stage.program_id,
                                                          RecoveryStage.order_no > stage.order_no)
                              .order_by(RecoveryStage.order_no).limit(1))

    def activity(self, activity_id: int) -> StageActivity | None:
        return self.db.get(StageActivity, activity_id)

    def criterion(self, criterion_id: int) -> StageCriterion | None:
        return self.db.get(StageCriterion, criterion_id)

    def active_criteria(self, stage_id: int) -> list[StageCriterion]:
        return list(self.db.scalars(select(StageCriterion).where(StageCriterion.stage_id == stage_id,
                                                                 StageCriterion.is_active.is_(True))
                                    .order_by(StageCriterion.id)))

    def rule(self, rule_id: int) -> WarningRule | None:
        return self.db.get(WarningRule, rule_id)

    def active_rules(self, program_id: int) -> list[WarningRule]:
        return list(self.db.scalars(select(WarningRule).where(WarningRule.program_id == program_id,
                                                              WarningRule.is_active.is_(True))
                                    .order_by(WarningRule.id)))

    def transitions(self, case_id: int) -> list[StageTransition]:
        """История переходов между этапами программы случая."""
        return list(self.db.scalars(select(StageTransition).where(StageTransition.case_id == case_id)
                                    .order_by(StageTransition.decided_at)))


class DiaryRepository(BaseRepository):
    def on_date(self, case_id: int, day: date) -> DiaryEntry | None:
        return self.db.scalar(select(DiaryEntry).where(DiaryEntry.case_id == case_id, DiaryEntry.entry_date == day))

    def history(self, case_id: int, date_from: date | None = None, date_to: date | None = None) -> list[DiaryEntry]:
        q = select(DiaryEntry).where(DiaryEntry.case_id == case_id)
        if date_from:
            q = q.where(DiaryEntry.entry_date >= date_from)
        if date_to:
            q = q.where(DiaryEntry.entry_date <= date_to)
        return list(self.db.scalars(q.order_by(DiaryEntry.entry_date)))

    def last(self, case_id: int, n: int, since: date | None = None) -> list[DiaryEntry]:
        """Последние n записей (в хронологическом порядке)."""
        q = select(DiaryEntry).where(DiaryEntry.case_id == case_id)
        if since:
            q = q.where(DiaryEntry.entry_date >= since)
        rows = list(self.db.scalars(q.order_by(DiaryEntry.entry_date.desc()).limit(n)))
        return rows[::-1]


class CompletionRepository(BaseRepository):
    def get(self, activity_id: int, plan_date: date) -> ActivityCompletion | None:
        return self.db.scalar(select(ActivityCompletion).where(ActivityCompletion.activity_id == activity_id,
                                                               ActivityCompletion.plan_date == plan_date))

    def done_dates(self, activity_ids: list[int], date_from: date, date_to: date) -> set[tuple[int, date]]:
        if not activity_ids:
            return set()
        rows = self.db.execute(select(ActivityCompletion.activity_id, ActivityCompletion.plan_date)
                               .where(ActivityCompletion.activity_id.in_(activity_ids),
                                      ActivityCompletion.plan_date.between(date_from, date_to)))
        return {(a, d) for a, d in rows}

    def history(self, activity_ids: list[int], date_from: date, date_to: date) -> list[ActivityCompletion]:
        if not activity_ids:
            return []
        return list(self.db.scalars(select(ActivityCompletion)
                                    .where(ActivityCompletion.activity_id.in_(activity_ids),
                                           ActivityCompletion.plan_date.between(date_from, date_to))
                                    .order_by(ActivityCompletion.plan_date.desc())))


class AnalysisRepository(BaseRepository):
    def last(self, case_id: int) -> AnalysisResult | None:
        return self.db.scalar(select(AnalysisResult).where(AnalysisResult.case_id == case_id)
                              .order_by(AnalysisResult.id.desc()).limit(1))


class NotificationRepository(BaseRepository):
    def exists(self, case_id: int, stage_id: int, kind: str, rule_id: int | None, source_date: date | None) -> bool:
        q = select(Notification.id).where(Notification.case_id == case_id, Notification.stage_id == stage_id,
                                          Notification.kind == kind)
        if rule_id is not None:
            q = q.where(Notification.rule_id == rule_id)
        if source_date is not None:
            q = q.where(Notification.source_date == source_date)
        return self.db.scalar(q.limit(1)) is not None

    def of_doctor(self, doctor_id: int, unread_only: bool = False) -> list[Notification]:
        q = select(Notification).join(RecoveryCase).where(RecoveryCase.doctor_id == doctor_id)
        if unread_only:
            q = q.where(Notification.is_read.is_(False))
        return list(self.db.scalars(q.order_by(Notification.source_date.desc(), Notification.created_at.desc(), Notification.id.desc()).limit(200)))

    def of_case(self, case_id: int) -> list[Notification]:
        return list(self.db.scalars(select(Notification).where(Notification.case_id == case_id)
                                    .order_by(Notification.source_date.desc(), Notification.created_at.desc(), Notification.id.desc())))

    def get(self, notification_id: int) -> Notification | None:
        return self.db.get(Notification, notification_id)
