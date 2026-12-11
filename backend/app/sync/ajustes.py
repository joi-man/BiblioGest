"""Equipo: preferencias que no deben cambiar al restaurar una copia (por eso van en un archivo)."""
import json
from pathlib import Path
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.sync import copias

COPIA_CADA_HORAS = "copia_cada_horas"
POR_DEFECTO: Dict[str, Any] = {COPIA_CADA_HORAS: 24}


def _archivo(db: Session) -> Path:
    return copias.ruta_de_la_base(db).parent / "ajustes.json"


def leer(db: Session) -> Dict[str, Any]:
    try:
        guardados = json.loads(_archivo(db).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        guardados = {}
    return {**POR_DEFECTO, **guardados}


def guardar(db: Session, cambios: Dict[str, Any]) -> Dict[str, Any]:
    nuevos = {**leer(db), **cambios}
    _archivo(db).write_text(json.dumps(nuevos), encoding="utf-8")
    return nuevos
