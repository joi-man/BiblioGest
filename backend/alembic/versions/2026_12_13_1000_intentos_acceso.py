"""Intentos de acceso fallidos guardados en la base

Revision ID: d0e1f2a3b4c5
Revises: c9d0e1f2a3b4
Create Date: 2026-12-13

"""
from typing import Sequence, Union

from alembic import op

from app.modelos.intento_acceso import IntentoAcceso


revision: str = 'd0e1f2a3b4c5'
down_revision: Union[str, None] = 'c9d0e1f2a3b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    IntentoAcceso.__table__.create(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    op.drop_table('intentos_acceso')
