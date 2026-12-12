"""Tablas exportables de los listados de autores, multas y bitacora.

Cada una muestra los mismos datos que la grilla de pantalla y, bajo el titulo, los
filtros con los que se pidio.
"""
from typing import Optional, Sequence

from app.core import reloj
from app.core.hora_paraguay import a_paraguay
from app.modelos.autor import Autor
from app.modelos.bitacora import BitacoraAccion
from app.modelos.multa import Multa
from app.servicios.exportacion.tabla_exportable import TablaExportable
from app.servicios.exportacion.texto_listado import describir_filtros, etiqueta, generado_en, texto
from app.servicios.prestamos import sancion_servicio

_FORMATO_FECHA = "%d/%m/%Y %H:%M"
_MOTIVOS = {"retraso": "Retraso", "dano_menor": "Daño menor", "dano_mayor": "Daño mayor", "perdido": "Material perdido"}
_RESOLUCIONES = {
    "devolvio_material": "Devolvió el mismo material",
    "entrego_nuevo": "Entregó uno nuevo",
    "repuso_material": "Entregó uno nuevo",
    "pago_costo": "Pagó el costo",
    "otra": "Otra forma",
    "vencio_el_plazo": "Venció el plazo",
}


def _fecha(valor) -> str:
    return a_paraguay(valor).strftime(_FORMATO_FECHA) if valor else ""


def tabla_de_autores(autores: Sequence[Autor], cantidades: dict, busqueda: Optional[str] = None) -> TablaExportable:
    filas = [[a.nombre, str(cantidades.get(a.id, 0))] for a in autores]
    return TablaExportable(
        titulo="Autores de BiblioGest",
        columnas=["Nombre", "Materiales"],
        filas=filas,
        descripcion=describir_filtros(busqueda=busqueda) + f" | Total: {len(filas)} | {generado_en()}",
    )


def _estado_de_multa(multa: Multa) -> str:
    if sancion_servicio.esta_vigente(multa, reloj.ahora_utc()):
        if multa.tipo == "suspension" and multa.bloqueado_hasta:
            return f"Hasta {_fecha(multa.bloqueado_hasta)}"
        return "Vigente"
    base = {"cumplida": "Cumplida", "anulada": "Anulada"}.get(multa.estado, "Vencida")
    if multa.estado == "cumplida" and multa.resolucion:
        detalle = _RESOLUCIONES.get(multa.resolucion, "")
        if multa.resolucion == "pago_costo" and multa.monto_pagado is not None:
            detalle += f" (Gs. {int(multa.monto_pagado):,})".replace(",", ".")
        return f"{base} · {detalle}" if detalle else base
    return base


def tabla_de_multas(multas: Sequence[Multa], filtro: Optional[str] = None, busqueda: Optional[str] = None) -> TablaExportable:
    filas = [
        [
            f"{m.usuario.nombre} {m.usuario.apellido}",
            m.usuario.numero_documento,
            "Reposición" if m.tipo == "reposicion" else "Suspensión",
            _MOTIVOS.get(m.motivo, "Otro motivo"),
            _fecha(m.fecha_creacion),
            _estado_de_multa(m),
        ]
        for m in multas
    ]
    return TablaExportable(
        titulo="Multas de BiblioGest",
        columnas=["Persona", "Documento", "Tipo", "Motivo", "Desde", "Estado"],
        filas=filas,
        descripcion=describir_filtros(multas=filtro, busqueda=busqueda) + f" | Total: {len(filas)} | {generado_en()}",
    )


def _detalles(valor: Optional[dict]) -> str:
    if not valor:
        return ""
    return ", ".join(f"{clave}: {dato}" for clave, dato in valor.items())


def tabla_de_bitacora(
    acciones: Sequence[BitacoraAccion],
    accion: Optional[str] = None,
    busqueda: Optional[str] = None,
    rango: Optional[str] = None,
) -> TablaExportable:
    filas = [
        [
            _fecha(a.fecha_accion),
            f"{a.usuario.nombre} {a.usuario.apellido}" if a.usuario else "",
            a.usuario.username if a.usuario else "",
            etiqueta(a.accion),
            texto(a.tabla_afectada),
            _detalles(a.detalles),
            texto(a.ip_address),
        ]
        for a in acciones
    ]
    return TablaExportable(
        titulo="Bitácora de BiblioGest",
        columnas=["Fecha", "Persona", "Usuario", "Acción", "Sobre", "Detalles", "Dirección"],
        filas=filas,
        descripcion=describir_filtros(accion=accion, busqueda=busqueda, rango=rango)
        + f" | Total: {len(filas)} | {generado_en()}",
    )
