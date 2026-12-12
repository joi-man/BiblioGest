"""Ordenar las grillas por la columna que elige quien las usa (ascendente o descendente)."""

from tests.conftest import _crear_usuario, encabezados
from tests.test_devoluciones_y_vencimientos import devolver, prestar_directo


def _nombres(cuerpo):
    return [f["username"] for f in cuerpo["items"]]


def test_usuarios_se_ordenan_por_nombre_y_documento_en_ambos_sentidos(cliente, db, admin):
    _crear_usuario(db, "zeta", "estudiante", "D-900")
    _crear_usuario(db, "alfa", "estudiante", "D-100")
    h = encabezados(admin)

    asc = cliente.get("/api/usuarios/buscar?orden=documento&direccion=asc", headers=h).json()
    desc = cliente.get("/api/usuarios/buscar?orden=documento&direccion=desc", headers=h).json()

    documentos = [u["numero_documento"] for u in asc["items"]]
    assert documentos == sorted(documentos)
    assert [u["numero_documento"] for u in desc["items"]] == sorted(documentos, reverse=True)


def test_el_orden_vale_para_toda_la_tabla_no_solo_la_pagina(cliente, db, admin):
    for i in range(6):
        _crear_usuario(db, f"usr{i}", "estudiante", f"D-{500 + i}")
    h = encabezados(admin)

    primera = cliente.get("/api/usuarios/buscar?orden=documento&direccion=desc&tamano=3&pagina=1", headers=h).json()
    segunda = cliente.get("/api/usuarios/buscar?orden=documento&direccion=desc&tamano=3&pagina=2", headers=h).json()

    juntos = [u["numero_documento"] for u in primera["items"] + segunda["items"]]
    assert juntos == sorted(juntos, reverse=True)  # pagina 2 continua donde termina la 1


def test_una_columna_que_no_existe_se_rechaza_y_la_direccion_se_valida(cliente, admin):
    h = encabezados(admin)

    assert cliente.get("/api/usuarios/buscar?orden=contrasena_hash", headers=h).status_code == 400
    assert cliente.get("/api/usuarios/buscar?orden=nombre&direccion=arriba", headers=h).status_code == 422
    assert cliente.get("/api/usuarios/buscar", headers=h).status_code == 200  # sin orden: el de siempre


def test_materiales_y_autores_se_ordenan(cliente, db, admin, categoria_libros, crear_material):
    crear_material(categoria_libros, "B-2", titulo="Beta")
    crear_material(categoria_libros, "A-1", titulo="Alfa")
    crear_material(categoria_libros, "C-3", titulo="Gamma")
    h = encabezados(admin)

    por_titulo = cliente.get("/api/materiales/buscar?orden=titulo&direccion=desc", headers=h).json()
    por_categoria = cliente.get("/api/materiales/buscar?orden=categoria", headers=h)
    autores = cliente.get("/api/autores/buscar?orden=materiales&direccion=desc", headers=h)

    assert [m["titulo"] for m in por_titulo["items"]] == ["Gamma", "Beta", "Alfa"]
    assert por_categoria.status_code == 200 and autores.status_code == 200


def test_multas_y_bitacora_se_ordenan(cliente, db, admin, bibliotecario, estudiante):
    cliente.post(
        "/api/multas/",
        json={"usuario_id": str(estudiante.id), "tipo": "suspension", "motivo": "retraso", "dias": 3},
        headers=encabezados(bibliotecario),
    )
    cliente.post(
        "/api/multas/",
        json={"usuario_id": str(estudiante.id), "tipo": "reposicion", "motivo": "perdido"},
        headers=encabezados(bibliotecario),
    )
    h = encabezados(admin)

    multas = cliente.get("/api/multas/?orden=tipo&direccion=desc", headers=h).json()
    bitacora = cliente.get("/api/bitacora/?orden=accion&direccion=asc", headers=h).json()
    malo = cliente.get("/api/bitacora/?orden=detalles", headers=h)

    assert [m["tipo"] for m in multas["items"]] == ["suspension", "reposicion"]
    acciones = [b["accion"] for b in bitacora["items"]]
    assert acciones == sorted(acciones)
    assert malo.status_code == 400


def test_los_reportes_se_ordenan_por_el_titulo_de_su_columna(
    cliente, db, admin, estudiante, otro_estudiante, categoria_libros, crear_material
):
    uno = prestar_directo(cliente, admin, estudiante, crear_material(categoria_libros, "R-1"))
    dos = prestar_directo(cliente, admin, otro_estudiante, crear_material(categoria_libros, "R-2"))
    h = encabezados(admin)

    asc = cliente.get("/api/reportes/prestamos?orden=Persona&direccion=asc", headers=h).json()
    desc = cliente.get("/api/reportes/prestamos?orden=Persona&direccion=desc", headers=h).json()
    atraso = cliente.get("/api/reportes/vencidos?orden=D%C3%ADas%20de%20atraso&direccion=desc", headers=h)
    exportado = cliente.get("/api/reportes/prestamos/exportar?formato=csv&orden=Persona&direccion=desc", headers=h)
    malo = cliente.get("/api/reportes/prestamos?orden=Materiales", headers=h)

    personas_asc = [fila[1] for fila in asc["filas"]]
    assert personas_asc == sorted(personas_asc, key=str.lower)
    assert [fila[1] for fila in desc["filas"]] == list(reversed(personas_asc))
    assert atraso.status_code == 200
    assert exportado.status_code == 200
    assert malo.status_code == 400
