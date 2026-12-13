"""ORM-модели: 14 таблиц базы данных (см. ER-диаграмму).

База знаний – таблицы stage_criteria (критерии завершения этапов) и warning_rules (условия формирования
предупреждений): их задает врач, а модуль анализа применяет к фактам – записям дневника и выполнениям мероприятий.
"""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (BigInteger, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, SmallInteger,
                        String, Text, UniqueConstraint, func)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base

METRICS = ("pain", "swelling", "well_being", "adherence")
OPERATORS = ("<=", "<", ">=", ">", "=")


class User(Base):
    """Учетная запись врача или спортсмена."""
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role in ('doctor', 'athlete')", name="ck_users_role"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    login: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    specialization: Mapped[str | None] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Athlete(Base):
    """Профиль спортсмена, связанный с учетной записью «один к одному»."""
    __tablename__ = "athletes"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    birth_date: Mapped[date] = mapped_column(Date, nullable=False)
    sport: Mapped[str] = mapped_column(String(100), nullable=False)
    user: Mapped[User] = relationship(lazy="joined")


class RecoveryCase(Base):
    """Случай восстановления: травма спортсмена, которую ведет врач."""
    __tablename__ = "recovery_cases"
    __table_args__ = (CheckConstraint("status in ('active', 'completed')", name="ck_case_status"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id", ondelete="RESTRICT"), nullable=False)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    injury_name: Mapped[str] = mapped_column(String(150), nullable=False)
    injury_date: Mapped[date] = mapped_column(Date, nullable=False)
    injury_details: Mapped[str | None] = mapped_column(Text)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    athlete: Mapped[Athlete] = relationship(lazy="joined")
    doctor: Mapped[User] = relationship(lazy="joined")
    program: Mapped["RecoveryProgram | None"] = relationship(back_populates="case", uselist=False)


class RecoveryProgram(Base):
    """Индивидуальная программа восстановления (одна на случай)."""
    __tablename__ = "recovery_programs"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("recovery_cases.id", ondelete="CASCADE"), unique=True, nullable=False)
    goal: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    case: Mapped[RecoveryCase] = relationship(back_populates="program")
    stages: Mapped[list["RecoveryStage"]] = relationship(order_by="RecoveryStage.order_no", back_populates="program")
    rules: Mapped[list["WarningRule"]] = relationship(order_by="WarningRule.id")


class RecoveryStage(Base):
    """Этап программы: запланирован, текущий или завершен."""
    __tablename__ = "recovery_stages"
    __table_args__ = (UniqueConstraint("program_id", "order_no", name="uq_stage_order"),
                      CheckConstraint("status in ('planned', 'current', 'completed')", name="ck_stage_status"))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    program_id: Mapped[int] = mapped_column(ForeignKey("recovery_programs.id", ondelete="CASCADE"), nullable=False)
    order_no: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    planned_days: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="planned")
    started_at: Mapped[date | None] = mapped_column(Date)
    completed_at: Mapped[date | None] = mapped_column(Date)
    program: Mapped[RecoveryProgram] = relationship(back_populates="stages")
    activities: Mapped[list["StageActivity"]] = relationship(order_by="StageActivity.id")
    criteria: Mapped[list["StageCriterion"]] = relationship(order_by="StageCriterion.id")


class StageActivity(Base):
    """Восстановительное мероприятие этапа. Изменение создает новую версию: старая закрывается датой valid_to."""
    __tablename__ = "stage_activities"
    __table_args__ = (CheckConstraint("periodicity_days between 1 and 30", name="ck_activity_period"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    stage_id: Mapped[int] = mapped_column(ForeignKey("recovery_stages.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    periodicity_days: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    volume: Mapped[str] = mapped_column(String(100), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text)
    valid_from: Mapped[date | None] = mapped_column(Date)
    valid_to: Mapped[date | None] = mapped_column(Date)


class ActivityCompletion(Base):
    """Отметка спортсмена о выполнении мероприятия в запланированный день."""
    __tablename__ = "activity_completions"
    __table_args__ = (UniqueConstraint("activity_id", "plan_date", name="uq_completion"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("stage_activities.id", ondelete="RESTRICT"), nullable=False)
    plan_date: Mapped[date] = mapped_column(Date, nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    comment: Mapped[str | None] = mapped_column(String(300))
    activity: Mapped[StageActivity] = relationship(lazy="joined")


class DiaryEntry(Base):
    """Запись дневника состояния: боль, отечность и самочувствие по шкале 0–10."""
    __tablename__ = "diary_entries"
    __table_args__ = (UniqueConstraint("case_id", "entry_date", name="uq_diary_day"),
                      CheckConstraint("pain_level between 0 and 10 and swelling_level between 0 and 10 "
                                      "and well_being between 0 and 10", name="ck_diary_scales"))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("recovery_cases.id", ondelete="CASCADE"), nullable=False)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    pain_level: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    swelling_level: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    well_being: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class StageCriterion(Base):
    """Критерий завершения этапа (база знаний): показатель, оператор сравнения и целевое значение."""
    __tablename__ = "stage_criteria"
    __table_args__ = (CheckConstraint("metric in ('pain', 'swelling', 'well_being', 'adherence')", name="ck_crit_metric"),
                      CheckConstraint("operator in ('<=', '<', '>=', '>', '=')", name="ck_crit_operator"))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    stage_id: Mapped[int] = mapped_column(ForeignKey("recovery_stages.id", ondelete="CASCADE"), nullable=False)
    metric: Mapped[str] = mapped_column(String(16), nullable=False)
    operator: Mapped[str] = mapped_column(String(2), nullable=False)
    target_value: Mapped[Decimal] = mapped_column(Numeric(6, 1), nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")


class WarningRule(Base):
    """Условие формирования предупреждения (база знаний): порог или последовательное ухудшение показателя."""
    __tablename__ = "warning_rules"
    __table_args__ = (CheckConstraint("kind in ('threshold', 'trend')", name="ck_rule_kind"),
                      CheckConstraint("metric in ('pain', 'swelling', 'well_being')", name="ck_rule_metric"),
                      CheckConstraint("window_size between 2 and 10", name="ck_rule_window"))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    program_id: Mapped[int] = mapped_column(ForeignKey("recovery_programs.id", ondelete="CASCADE"), nullable=False)
    metric: Mapped[str] = mapped_column(String(16), nullable=False)
    kind: Mapped[str] = mapped_column(String(10), nullable=False)
    operator: Mapped[str | None] = mapped_column(String(2))
    threshold: Mapped[Decimal | None] = mapped_column(Numeric(6, 1))
    window_size: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=3)
    message: Mapped[str] = mapped_column(String(300), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")


class AnalysisResult(Base):
    """Результат автоматического анализа текущего этапа."""
    __tablename__ = "analysis_results"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("recovery_cases.id", ondelete="CASCADE"), nullable=False)
    stage_id: Mapped[int] = mapped_column(ForeignKey("recovery_stages.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    trigger: Mapped[str] = mapped_column(String(40), nullable=False)
    adherence_pct: Mapped[Decimal | None] = mapped_column(Numeric(5, 1))
    all_required_met: Mapped[bool] = mapped_column(Boolean, nullable=False)
    items: Mapped[list["CriterionResult"]] = relationship(order_by="CriterionResult.id", cascade="all, delete-orphan")


class CriterionResult(Base):
    """Состояние одного критерия в результате анализа: выполнен, не выполнен или недостаточно данных."""
    __tablename__ = "criterion_results"
    __table_args__ = (CheckConstraint("state in ('met', 'not_met', 'no_data')", name="ck_crit_state"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    analysis_id: Mapped[int] = mapped_column(ForeignKey("analysis_results.id", ondelete="CASCADE"), nullable=False)
    criterion_id: Mapped[int] = mapped_column(ForeignKey("stage_criteria.id", ondelete="CASCADE"), nullable=False)
    actual_value: Mapped[Decimal | None] = mapped_column(Numeric(6, 1))
    state: Mapped[str] = mapped_column(String(8), nullable=False)
    criterion: Mapped[StageCriterion] = relationship(lazy="joined")


class Notification(Base):
    """Сообщение врачу: предупреждение по условию или сообщение о выполнении обязательных критериев этапа."""
    __tablename__ = "notifications"
    __table_args__ = (CheckConstraint("kind in ('warning', 'stage_ready')", name="ck_notification_kind"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("recovery_cases.id", ondelete="CASCADE"), nullable=False)
    stage_id: Mapped[int] = mapped_column(ForeignKey("recovery_stages.id", ondelete="CASCADE"), nullable=False)
    rule_id: Mapped[int | None] = mapped_column(ForeignKey("warning_rules.id", ondelete="SET NULL"))
    kind: Mapped[str] = mapped_column(String(12), nullable=False)
    source_date: Mapped[date] = mapped_column(Date, nullable=False)
    actual_value: Mapped[str | None] = mapped_column(String(60))
    message: Mapped[str] = mapped_column(String(400), nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    case: Mapped[RecoveryCase] = relationship(lazy="joined")


class StageTransition(Base):
    """Переход на следующий этап, подтвержденный врачом."""
    __tablename__ = "stage_transitions"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("recovery_cases.id", ondelete="CASCADE"), nullable=False)
    from_stage_id: Mapped[int] = mapped_column(ForeignKey("recovery_stages.id", ondelete="RESTRICT"), nullable=False)
    to_stage_id: Mapped[int | None] = mapped_column(ForeignKey("recovery_stages.id", ondelete="RESTRICT"))
    doctor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    comment: Mapped[str | None] = mapped_column(Text)
