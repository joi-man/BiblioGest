"""Comprobaciones de seguridad al arrancar el servidor en produccion.

Un servidor expuesto a internet no debe firmar sesiones con la clave de ejemplo
ni aceptar peticiones de cualquier sitio web. Fuera de produccion (pruebas,
desarrollo, ejecutable de escritorio) nada de esto se exige.
"""
import logging
import os
from typing import List, Mapping, Optional

from app.core.config import Configuracion

logger = logging.getLogger(__name__)

SECRETO_DE_EJEMPLO = "tu-secreto-super-seguro-cambiar-en-produccion"
LONGITUD_MINIMA_SECRETO = 32

# Webs que siempre se aceptan en el navegador: la publicada en Vercel y el desarrollo local.
PATRON_ORIGENES_CONOCIDOS = (
    r"^(https://bibliogest[a-z0-9-]*\.vercel\.app|http://(localhost|127\.0\.0\.1)(:\d+)?)$"
)


class ConfiguracionInsegura(RuntimeError):
    """El servidor no arranca con esta configuracion en produccion."""


def es_produccion(config: Configuracion, entorno: Optional[Mapping[str, str]] = None) -> bool:
    """Produccion es `ENTORNO=produccion` o correr en Render (que define `RENDER`)."""
    entorno = os.environ if entorno is None else entorno
    return (
        config.ENTORNO.lower() == "produccion"
        or bool(entorno.get("RENDER"))
    ) and config.MODO_APLICACION != "local"


def problemas_del_secreto(config: Configuracion) -> List[str]:
    problemas = []
    if config.SECRETO_JWT == SECRETO_DE_EJEMPLO:
        problemas.append("SECRETO_JWT tiene el valor de ejemplo")
    elif len(config.SECRETO_JWT) < LONGITUD_MINIMA_SECRETO:
        problemas.append(f"SECRETO_JWT debe tener al menos {LONGITUD_MINIMA_SECRETO} caracteres")
    return problemas


def verificar(config: Configuracion, entorno: Optional[Mapping[str, str]] = None) -> None:
    """Detiene el arranque en produccion si la clave de sesion no es segura."""
    if not es_produccion(config, entorno):
        return
    problemas = problemas_del_secreto(config)
    if problemas:
        raise ConfiguracionInsegura(
            "Configuracion insegura para produccion: " + "; ".join(problemas)
            + ". Define una clave larga y aleatoria en la variable SECRETO_JWT."
        )


def origenes_permitidos(config: Configuracion, entorno: Optional[Mapping[str, str]] = None) -> List[str]:
    """Origenes escritos en `ORIGENES_PERMITIDOS`. En produccion se ignora el comodin `*`."""
    lista = [o.strip() for o in config.ORIGENES_PERMITIDOS.split(",") if o.strip()]
    if "*" in lista and es_produccion(config, entorno):
        logger.warning(
            "ORIGENES_PERMITIDOS=* se ignora en produccion: solo se aceptan los dominios "
            "indicados y la web de Vercel de BiblioGest."
        )
        lista = [o for o in lista if o != "*"]
    return lista


def regex_de_origenes(config: Configuracion, entorno: Optional[Mapping[str, str]] = None) -> Optional[str]:
    """Patron de origenes conocidos; fuera de produccion se acepta todo, como antes."""
    return PATRON_ORIGENES_CONOCIDOS if es_produccion(config, entorno) else None
