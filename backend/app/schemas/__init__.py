"""Модуль проверки входных данных: схемы DTO запросов REST API (Pydantic). Предметные проверки
(диапазоны, даты, обязательность) выполняют сервисы, чтобы сообщения были понятны пользователю."""
from datetime import date

from pydantic import BaseModel


class LoginIn(BaseModel):
    login: str
    password: str


class AthleteIn(BaseModel):
    full_name: str = ""
    login: str = ""
    birth_date: date | None = None
    sport: str = ""


class LinkIn(BaseModel):
    login: str = ""


class CaseIn(BaseModel):
    athlete_id: int
    injury_name: str = ""
    injury_date: date | None = None
    injury_details: str | None = None
    start_date: date | None = None


class ProgramIn(BaseModel):
    goal: str = ""


class StageIn(BaseModel):
    title: str = ""
    description: str | None = None
    planned_days: int | None = None


class ActivityIn(BaseModel):
    name: str = ""
    periodicity_days: int | None = None
    volume: str = ""
    comment: str | None = None


class CriterionIn(BaseModel):
    metric: str = ""
    operator: str = ""
    target_value: float | None = None
    is_required: bool = True


class RuleIn(BaseModel):
    kind: str = ""
    metric: str = ""
    operator: str | None = None
    threshold: float | None = None
    window_size: int | None = None
    message: str = ""


class DiaryIn(BaseModel):
    entry_date: date | None = None
    pain_level: int | None = None
    swelling_level: int | None = None
    well_being: int | None = None
    comment: str | None = None


class CompletionIn(BaseModel):
    activity_id: int
    plan_date: date
    comment: str | None = None


class TransitionIn(BaseModel):
    comment: str | None = None
