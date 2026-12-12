"""Consulta de la bitacora de auditoria (solo administrador)."""
from datetime import datetime

from app.modelos.bitacora import BitacoraAccion
from app.servicios import bitacora_servicio
from tests.conftest import encabezados


def _registrar(db, usuario, accion, tabla=None, fecha=None):
    fila = bitacora_servicio.registrar_accion(db, usuario.id if usuario else None, accion, tabla)
    if fecha:
        fila.fecha_accion = fecha
        db.commit()
    return fila


def test_solo_el_administrador_ve_la_bitacora(cliente, admin, bibliotecario, estudiante):
    assert cliente.get("/api/bitacora/", headers=encabezados(admin)).status_code == 200
    assert cliente.get("/api/bitacora/", headers=encabezados(bibliotecario)).status_code == 403
    assert cliente.get("/api/bitacora/", headers=encabezados(estudiante)).status_code == 403
    assert cliente.get("/api/bitacora/").status_code == 401


def test_lista_lo_mas_reciente_primero_con_quien_lo_hizo(cliente, db, admin, estudiante):
    _registrar(db, estudiante, "LOGIN", fecha=datetime(2026, 10, 1, 12))
    _registrar(db, admin, "MULTA_CREADA", "multas", fecha=datetime(2026, 10, 2, 12))
    _registrar(db, None, "LOGIN_FAILED", fecha=datetime(2026, 10, 3, 12))

    cuerpo = cliente.get("/api/bitacora/", headers=encabezados(admin)).json()

    assert [f["accion"] for f in cuerpo["items"]] == ["LOGIN_FAILED", "MULTA_CREADA", "LOGIN"]
    assert cuerpo["items"][0]["persona"] == ""  # intento sin cuenta
    assert cuerpo["items"][1]["username"] == "admin"
    assert cuerpo["items"][2]["persona"] == "Maria Prueba" or cuerpo["items"][2]["username"] == estudiante.username
    assert cuerpo["total"] == 3


def test_filtra_por_accion_persona_y_fechas(cliente, db, admin, estudiante):
    _registrar(db, estudiante, "LOGIN", fecha=datetime(2026, 10, 1, 12))
    _registrar(db, estudiante, "LOGIN_FAILED", fecha=datetime(2026, 10, 5, 12))
    _registrar(db, admin, "LOGIN", fecha=datetime(2026, 10, 9, 12))
    h = encabezados(admin)

    por_accion = cliente.get("/api/bitacora/?accion=LOGIN_FAILED", headers=h).json()
    por_persona = cliente.get(f"/api/bitacora/?q={estudiante.username}", headers=h).json()
    por_fecha = cliente.get("/api/bitacora/?desde=2026-10-04&hasta=2026-10-06", headers=h).json()

    assert por_accion["total"] == 1
    assert por_persona["total"] == 2
    assert [f["accion"] for f in por_fecha["items"]] == ["LOGIN_FAILED"]


def test_rango_de_fechas_al_reves_se_rechaza(cliente, admin):
    r = cliente.get("/api/bitacora/?desde=2026-10-06&hasta=2026-10-04", headers=encabezados(admin))

    assert r.status_code == 400


def test_se_pagina_y_ofrece_los_tipos_de_accion(cliente, db, admin):
    for i in range(12):
        _registrar(db, admin, "LOGIN" if i % 2 else "UPDATE", fecha=datetime(2026, 10, 1 + i, 12))
    h = encabezados(admin)

    pagina = cliente.get("/api/bitacora/?pagina=2&tamano=5", headers=h).json()
    acciones = cliente.get("/api/bitacora/acciones", headers=h).json()

    assert len(pagina["items"]) == 5 and pagina["total"] == 12 and pagina["total_paginas"] == 3
    assert acciones == ["LOGIN", "UPDATE"]
