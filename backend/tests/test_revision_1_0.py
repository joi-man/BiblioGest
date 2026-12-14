"""Errores hallados al revisar el sistema antes de la 1.0."""
from app.servicios.exportacion.csv_exportador import a_csv
from app.servicios.exportacion.excel_exportador import a_excel
from app.servicios.exportacion.tabla_exportable import TablaExportable
from tests.conftest import encabezados
from tests.test_flujo_prestamos import accion, solicitar


def _directo(cliente, personal, usuario, material):
    return cliente.post("/api/prestamos/directo", headers=encabezados(personal),
                        json={"usuario_id": str(usuario.id), "material_ids": [str(material.id)]}).json()


def _devolver(cliente, personal, prestamo):
    return cliente.post(f"/api/devoluciones/{prestamo['id']}", headers=encabezados(personal),
                        json={"items": [{"prestamo_detalle_id": prestamo["detalles"][0]["id"]}]})


def test_no_se_elimina_un_material_ni_una_persona_con_prestamos_abiertos(
    cliente, admin, estudiante, categoria_libros, crear_material
):
    libro = crear_material(categoria_libros, "L-1")
    prestamo = _directo(cliente, admin, estudiante, libro)

    assert cliente.delete(f"/api/materiales/{libro.id}", headers=encabezados(admin)).status_code == 409
    assert cliente.delete(f"/api/usuarios/{estudiante.id}", headers=encabezados(admin)).status_code == 409

    assert _devolver(cliente, admin, prestamo).status_code == 200
    assert cliente.delete(f"/api/materiales/{libro.id}", headers=encabezados(admin)).status_code == 200
    assert cliente.delete(f"/api/usuarios/{estudiante.id}", headers=encabezados(admin)).status_code == 200


def test_no_se_entrega_a_quien_quedo_multado_o_suspendido(
    cliente, db, admin, estudiante, otro_estudiante, categoria_libros, crear_material
):
    pedido = solicitar(cliente, estudiante, crear_material(categoria_libros, "L-1")).json()["id"]
    otro = solicitar(cliente, otro_estudiante, crear_material(categoria_libros, "L-2")).json()["id"]
    cliente.post("/api/multas/", headers=encabezados(admin), json={
        "usuario_id": str(estudiante.id), "tipo": "suspension", "motivo": "otro", "dias": 5})

    respuesta = accion(cliente, admin, pedido, "entregar")
    assert respuesta.status_code == 409
    # La fecha de la suspension sale en hora de Paraguay (12:00 UTC = 09:00).
    assert "15/10/2026 09:00" in respuesta.json()["detail"]
    assert accion(cliente, admin, pedido, "aprobar").status_code == 409

    otro_estudiante.activo = False
    db.commit()
    assert accion(cliente, admin, otro, "aprobar").status_code == 409


def test_datos_de_registros_eliminados_dan_un_aviso_claro(
    cliente, admin, estudiante, categoria_libros, categoria_equipos, crear_material
):
    libro = crear_material(categoria_libros, "L-1")
    cliente.delete(f"/api/materiales/{libro.id}", headers=encabezados(admin))
    cliente.delete(f"/api/usuarios/{estudiante.id}", headers=encabezados(admin))
    cliente.delete(f"/api/categorias/{categoria_equipos.id}", headers=encabezados(admin))

    material = {"codigo": "L-1", "titulo": "Otro", "tipo_material": "libro", "categoria_id": str(categoria_libros.id)}
    usuario = {"username": "ana", "correo_electronico": "ana@prueba.com", "numero_documento": "D-003",
               "nombre": "A", "apellido": "B", "rol": "estudiante", "contrasena": "Clave-1234"}
    for ruta, datos in (("materiales", material), ("usuarios", usuario), ("categorias", {"nombre": "Equipos"})):
        respuesta = cliente.post(f"/api/{ruta}/", headers=encabezados(admin), json=datos)
        assert respuesta.status_code == 400, ruta
        assert "eliminad" in respuesta.json()["detail"]

    sin_categoria = {**material, "codigo": "L-9", "categoria_id": str(categoria_equipos.id)}
    assert cliente.post("/api/materiales/", headers=encabezados(admin), json=sin_categoria).status_code == 404


def test_edicion_de_usuarios(cliente, admin, estudiante):
    def editar(usuario, **datos):
        return cliente.put(f"/api/usuarios/{usuario.id}", headers=encabezados(admin), json=datos).status_code

    assert editar(estudiante, rol="superjefe") == 422
    assert editar(estudiante, nombre="") == 422
    assert editar(estudiante, correo_electronico="Ana@prueba.com") == 200
    assert editar(admin, rol="estudiante") == 400


def test_se_busca_por_nombre_y_apellido(cliente, admin, estudiante, categoria_libros, crear_material):
    prestamo = _directo(cliente, admin, estudiante, crear_material(categoria_libros, "L-1"))
    _devolver(cliente, admin, prestamo)

    for ruta in ("/api/prestamos/buscar?q=Ana Prueba", "/api/reportes/devoluciones?q=Ana Prueba"):
        assert cliente.get(ruta, headers=encabezados(admin)).json()["total"] == 1, ruta


def test_se_devuelve_un_material_que_ya_estaba_eliminado(
    cliente, db, admin, estudiante, categoria_libros, crear_material
):
    libro = crear_material(categoria_libros, "L-1")
    prestamo = _directo(cliente, admin, estudiante, libro)
    libro.eliminado = True  # datos de antes de que se impidiera borrarlo
    db.commit()

    assert _devolver(cliente, admin, prestamo).status_code == 200


def test_exportaciones_con_texto_raro():
    tabla = TablaExportable(titulo="T", columnas=["A", "B"], filas=[["=1+1", "+595981"]], descripcion="a\x01b")
    assert "'=1+1;+595981" in a_csv(tabla).decode("utf-8-sig")
    assert a_excel(tabla)
