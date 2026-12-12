from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel

from app.esquemas.tipos import FechaUTC


class BitacoraRespuesta(BaseModel):
    """Una accion registrada: quien la hizo, que hizo y sobre que."""

    id: UUID
    fecha_accion: FechaUTC
    accion: str
    tabla_afectada: Optional[str] = None
    registro_id: Optional[UUID] = None
    detalles: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    # Quien la hizo; vacios si no hay usuario (por ejemplo, un intento con una cuenta que no existe).
    persona: str = ""
    username: str = ""
