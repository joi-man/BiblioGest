"""Respaldo completo de la base de datos en un archivo que el administrador descarga.

Cada tabla se guarda con todas sus filas en un JSON comprimido (.json.gz). El archivo
trae datos personales y claves cifradas: debe guardarse en un lugar seguro.
"""
import gzip
import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import reloj
from app.core.config import configuracion
from app.core.database import Base

# Datos pasajeros que no sirven de respaldo (codigos de recuperacion vigentes e intentos de acceso).
_TABLAS_OMITIDAS = {"codigos_recuperacion", "intentos_acceso"}


def _valor(dato: Any) -> Any:
    if isinstance(dato, (datetime, date)):
        return dato.isoformat()
    if isinstance(dato, (UUID, Decimal)):
        return str(dato)
    if isinstance(dato, (bytes, bytearray)):
        return dato.hex()
    return dato


def generar(db: Session) -> bytes:
    """El respaldo, ya comprimido."""
    tablas = {}
    for tabla in Base.metadata.sorted_tables:
        if tabla.name in _TABLAS_OMITIDAS:
            continue
        columnas = [c.name for c in tabla.columns]
        filas = db.execute(select(tabla)).all()
        tablas[tabla.name] = [{c: _valor(v) for c, v in zip(columnas, fila)} for fila in filas]

    contenido = {
        "sistema": "BiblioGest",
        "version": configuracion.VERSION,
        "generado_utc": reloj.ahora_utc().isoformat(),
        "tablas": tablas,
    }
    texto = json.dumps(contenido, ensure_ascii=False, default=str)
    return gzip.compress(texto.encode("utf-8"))


def nombre_archivo() -> str:
    return f"respaldo_bibliogest_{reloj.ahora_utc():%Y%m%d_%H%M}.json.gz"
