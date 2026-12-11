from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import obtener_db
from app.core.dependencias import require_role
from app.modelos.usuario import Usuario
from app.servicios import ajustes_sistema_servicio as ajustes

router = APIRouter(prefix="/api/ajustes", tags=["Ajustes"])


class LimitePrestamos(BaseModel):
    max_prestamos_activos: int = Field(..., ge=1, le=ajustes.MAXIMO_PERMITIDO)


@router.get("/prestamos", response_model=LimitePrestamos)
def ver_limite(
    db: Session = Depends(obtener_db),
    personal: Usuario = Depends(require_role(["admin", "bibliotecario"])),
):
    """Cuantos materiales puede tener una persona a la vez."""
    return LimitePrestamos(max_prestamos_activos=ajustes.max_items_por_persona(db))


@router.put("/prestamos", response_model=LimitePrestamos)
def cambiar_limite(
    datos: LimitePrestamos,
    db: Session = Depends(obtener_db),
    admin: Usuario = Depends(require_role(["admin"])),
):
    """Cambia el limite (solo administradores)."""
    valor = ajustes.guardar_max_items(db, datos.max_prestamos_activos, admin)
    return LimitePrestamos(max_prestamos_activos=valor)
