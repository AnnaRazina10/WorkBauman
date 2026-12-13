"""Модуль настроек: параметры серверной части берутся из переменных окружения (файл .env)."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "postgresql+psycopg://recovery:recovery@postgres:5432/recovery")
    jwt_secret: str = os.getenv("JWT_SECRET", "change-me")
    jwt_ttl_hours: int = int(os.getenv("JWT_TTL_HOURS", "12"))
    initial_doctor_login: str = os.getenv("INITIAL_DOCTOR_LOGIN", "doctor")
    initial_doctor_password: str = os.getenv("INITIAL_DOCTOR_PASSWORD", "doctor12345")
    initial_doctor_name: str = os.getenv("INITIAL_DOCTOR_NAME", "Романцов Виктор Андреевич")
    demo_data: bool = os.getenv("DEMO_DATA", "false").lower() in ("1", "true", "yes")


settings = Settings()
