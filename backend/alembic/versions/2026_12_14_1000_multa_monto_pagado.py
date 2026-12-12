"""Multas: monto que se pago al cumplirlas con "Pago el costo"

Revision ID: e1f2a3b4c5d6
Revises: d0e1f2a3b4c5
Create Date: 2026-12-14

"""
from typing import Sequence, Union

from alembic import op

from app.core.migracion_multa_monto import agregar_monto_pagado


revision: str = 'e1f2a3b4c5d6'
down_revision: Union[str, None] = 'd0e1f2a3b4c5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    agregar_monto_pagado(op.get_bind())


def downgrade() -> None:
    op.drop_column('multas', 'monto_pagado')
