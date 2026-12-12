"""Agrega a una base existente el monto que se pago al cumplir una multa con "Pago el costo".

Lo usan la migracion de Alembic (servidor) y el arranque de la API y del ejecutable
de escritorio (SQLite, sin Alembic). Es repetible.
"""
from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection


def agregar_monto_pagado(conexion: Connection) -> None:
    columnas = {c["name"] for c in inspect(conexion).get_columns("multas")}
    if "monto_pagado" in columnas:
        return
    tipo = "NUMERIC(12, 2)"
    conexion.execute(text(f"ALTER TABLE multas ADD COLUMN monto_pagado {tipo}"))
