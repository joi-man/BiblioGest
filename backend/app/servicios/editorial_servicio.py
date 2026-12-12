"""Mantenimiento de editoriales.

La editorial es un dato de cada material. Este servicio permite ver cuantos
materiales tiene cada una y corregir su nombre en todos los materiales a la vez
(por ejemplo, unir "Planeta" y "Editorial Planeta").
"""
from typing import List, Tuple

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modelos.material import Material
from app.modelos.usuario import Usuario
from app.servicios import bitacora_servicio
from app.servicios.autores import busqueda_material

LARGO_MAXIMO = 200


def listar(db: Session) -> List[Tuple[str, int]]:
    """Cada editorial con la cantidad de materiales que la usan, en orden alfabetico."""
    consulta = (
        select(Material.editorial, func.count(Material.id))
        .where(
            Material.eliminado == False,  # noqa: E712
            Material.editorial.is_not(None),
            Material.editorial != "",
        )
        .group_by(Material.editorial)
    )
    filas = [(nombre, int(cantidad)) for nombre, cantidad in db.execute(consulta).all()]
    return sorted(filas, key=lambda fila: fila[0].lower())


def renombrar(db: Session, usuario: Usuario, actual: str, nuevo: str) -> int:
    """Cambia el nombre de una editorial en todos sus materiales. Devuelve cuantos cambio."""
    nuevo = nuevo.strip()
    if not nuevo:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "El nombre de la editorial no puede estar vacío")
    if len(nuevo) > LARGO_MAXIMO:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"El nombre admite hasta {LARGO_MAXIMO} caracteres")

    materiales = (
        db.execute(
            select(Material).where(Material.editorial == actual, Material.eliminado == False)  # noqa: E712
        )
        .scalars()
        .all()
    )
    if not materiales:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Editorial no encontrada")

    for material in materiales:
        material.editorial = nuevo
        busqueda_material.actualizar_texto(material)

    bitacora_servicio.registrar_accion(
        db=db,
        usuario_id=usuario.id,
        accion="EDITORIAL_RENOMBRADA",
        tabla_afectada="materiales",
        registro_id=None,
        detalles={"actual": actual, "nuevo": nuevo, "materiales": len(materiales)},
        confirmar=False,
    )
    db.commit()
    return len(materiales)
