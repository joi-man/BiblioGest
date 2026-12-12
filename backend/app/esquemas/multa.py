from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.constantes_inventario import patron_opciones
from app.core.constantes_prestamo import (
    MAX_DIAS_SUSPENSION,
    MOTIVOS_MULTA,
    RESOLUCIONES_MULTA,
    TIPOS_MULTA,
)
from app.esquemas.tipos import FechaUTC


class MultaCrear(BaseModel):
    usuario_id: UUID
    tipo: str = Field(..., pattern=patron_opciones(TIPOS_MULTA))
    motivo: str = Field(..., pattern=patron_opciones(MOTIVOS_MULTA))
    descripcion: Optional[str] = Field(None, max_length=500)
    # Solo para la suspension: cuantos dias no puede pedir materiales.
    dias: Optional[int] = Field(None, ge=1, le=MAX_DIAS_SUSPENSION)
    prestamo_detalle_id: Optional[UUID] = None


class MultaCumplir(BaseModel):
    resolucion: str = Field(..., pattern=patron_opciones(RESOLUCIONES_MULTA))
    observaciones: Optional[str] = Field(None, max_length=500)
    # Obligatorio cuando se cumple pagando el costo.
    monto: Optional[Decimal] = Field(None, gt=0, le=Decimal("999999999"), decimal_places=2)


class MultaAnular(BaseModel):
    motivo: str = Field(..., min_length=3, max_length=500)


class MultaRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    usuario_id: UUID
    prestamo_detalle_id: Optional[UUID] = None
    tipo: str
    motivo: str
    descripcion: Optional[str] = None
    bloqueado_hasta: Optional[FechaUTC] = None
    estado: str
    resolucion: Optional[str] = None
    monto_pagado: Optional[Decimal] = None
    observaciones_resolucion: Optional[str] = None
    fecha_resolucion: Optional[FechaUTC] = None
    fecha_creacion: Optional[FechaUTC] = None
    # True si hoy impide pedir materiales.
    vigente: bool = False


class MultaConPersona(MultaRespuesta):
    """Una multa de la vista central, con quien la tiene."""

    persona: str = ""
    username: str = ""
    numero_documento: str = ""


class ResumenMultas(BaseModel):
    """Las multas de una persona y, si no puede pedir materiales, por que."""

    restriccion: Optional[str] = None
    multas: List[MultaRespuesta]
