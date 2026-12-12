"""Ordenamiento de listados por la columna que elige quien usa la grilla.

Cada listado declara con que expresiones SQL se puede ordenar (una lista blanca):
nunca se arma un ORDER BY con texto que llega de afuera.
"""
from dataclasses import dataclass
from typing import Dict, Optional, Sequence, Union

from fastapi import HTTPException, status
from sqlalchemy.sql import Select
from sqlalchemy.sql.elements import ColumnElement

@dataclass(frozen=True)
class Inversa:
    """Columna que crece al reves que su expresion (por ejemplo, dias de atraso frente a la fecha limite)."""

    expresion: ColumnElement


Expresiones = Union[ColumnElement, Inversa, Sequence[ColumnElement]]


@dataclass(frozen=True)
class Orden:
    """Columna elegida y sentido. Sin columna, el listado conserva su orden habitual."""

    columna: Optional[str] = None
    ascendente: bool = True


def aplicar_orden(
    consulta: Select,
    orden: Orden,
    permitidas: Dict[str, Expresiones],
    desempate: ColumnElement,
) -> Select:
    """Ordena `consulta` por la columna pedida; `desempate` hace estable el orden entre paginas.

    Los vacios van siempre al final. Una columna que el listado no ofrece es un error 400.
    """
    if orden.columna is None:
        return consulta
    expresiones = permitidas.get(orden.columna)
    if expresiones is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"No se puede ordenar por '{orden.columna}'. Opciones: {', '.join(sorted(permitidas))}",
        )
    ascendente = orden.ascendente
    if isinstance(expresiones, Inversa):
        expresiones, ascendente = expresiones.expresion, not ascendente
    if not isinstance(expresiones, (list, tuple)):
        expresiones = [expresiones]
    criterios = [(e.asc() if ascendente else e.desc()).nulls_last() for e in expresiones]
    return consulta.order_by(None).order_by(*criterios, desempate)
