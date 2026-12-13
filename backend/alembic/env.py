"""Окружение Alembic: миграции применяются к базе данных из DATABASE_URL."""
from alembic import context

from app.core.db import Base, engine
import app.models  # noqa: F401  регистрирует таблицы в метаданных

target_metadata = Base.metadata

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()
