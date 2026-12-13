"""Начальная схема базы данных: 14 таблиц (см. ER-диаграмму)."""
from alembic import op

from app.core.db import Base
import app.models  # noqa: F401

revision = "0001_initial"
down_revision = None


def upgrade():
    Base.metadata.create_all(bind=op.get_bind())


def downgrade():
    Base.metadata.drop_all(bind=op.get_bind())
