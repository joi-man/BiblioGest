"""Multas: sanciones que bloquean nuevos prestamos

Revision ID: c9d0e1f2a3b4
Revises: b8c9d0e1f2a3
Create Date: 2026-12-12

"""
from typing import Sequence, Union

from alembic import op

from app.modelos.multa import Multa


revision: str = 'c9d0e1f2a3b4'
down_revision: Union[str, None] = 'b8c9d0e1f2a3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    Multa.__table__.create(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    op.drop_table('multas')
