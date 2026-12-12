"""Multas como sanciones: marcan quien esta multado y bloquean nuevos prestamos."""
from tests.conftest import encabezados
from tests.test_devoluciones_y_vencimientos import devolver, prestar_directo
from tests.test_flujo_prestamos import solicitar


def multar(cliente, personal, usuario, **extra):
    cuerpo = {"usuario_id": str(usuario.id), "tipo": "reposicion", "motivo": "perdido", **extra}
    return cliente.post("/api/multas/", json=cuerpo, headers=encabezados(personal))


def test_sin_multas_puede_pedir_materiales(cliente, estudiante, categoria_libros, crear_material):
    libro = crear_material(categoria_libros, "L-1")
    assert solicitar(cliente, estudiante, libro).status_code == 201
    resumen = cliente.get("/api/multas/mias", headers=encabezados(estudiante)).json()
    assert resumen["restriccion"] is None and resumen["multas"] == []


def test_una_multa_de_reposicion_bloquea_hasta_cumplirla(
    cliente, estudiante, bibliotecario, categoria_libros, crear_material
):
    libro = crear_material(categoria_libros, "L-1")
    multa = multar(cliente, bibliotecario, estudiante).json()
    assert multa["estado"] == "pendiente" and multa["vigente"] is True

    bloqueada = solicitar(cliente, estudiante, libro)
    assert bloqueada.status_code == 409
    assert "multa" in bloqueada.json()["detail"].lower()

    cumplida = cliente.post(
        f"/api/multas/{multa['id']}/cumplir",
        json={"resolucion": "entrego_nuevo"}, headers=encabezados(bibliotecario),
    )
    assert cumplida.status_code == 200
    assert cumplida.json()["estado"] == "cumplida" and cumplida.json()["vigente"] is False
    assert solicitar(cliente, estudiante, libro).status_code == 201


def test_una_suspension_bloquea_solo_durante_los_dias_indicados(
    cliente, estudiante, bibliotecario, categoria_libros, crear_material, reloj_prueba
):
    libro = crear_material(categoria_libros, "L-1")
    respuesta = multar(cliente, bibliotecario, estudiante, tipo="suspension", motivo="retraso", dias=3)
    assert respuesta.status_code == 201

    assert solicitar(cliente, estudiante, libro).status_code == 409
    assert "suspendido" in cliente.get("/api/multas/mias", headers=encabezados(estudiante)).json()["restriccion"]

    reloj_prueba.avanzar(days=4)
    assert solicitar(cliente, estudiante, libro).status_code == 201
    assert cliente.get("/api/multas/mias", headers=encabezados(estudiante)).json()["restriccion"] is None


def test_la_suspension_exige_dias(cliente, estudiante, bibliotecario):
    assert multar(cliente, bibliotecario, estudiante, tipo="suspension", motivo="retraso").status_code == 400


def test_anular_levanta_la_restriccion_y_no_se_resuelve_dos_veces(
    cliente, estudiante, bibliotecario, categoria_libros, crear_material
):
    libro = crear_material(categoria_libros, "L-1")
    multa = multar(cliente, bibliotecario, estudiante).json()

    anulada = cliente.post(
        f"/api/multas/{multa['id']}/anular", json={"motivo": "Registrada por error"},
        headers=encabezados(bibliotecario),
    )
    assert anulada.json()["estado"] == "anulada"
    assert solicitar(cliente, estudiante, libro).status_code == 201

    otra = cliente.post(
        f"/api/multas/{multa['id']}/cumplir", json={"resolucion": "pago_costo", "monto": 150000},
        headers=encabezados(bibliotecario),
    )
    assert otra.status_code == 409


def test_devolver_un_material_perdido_deja_una_multa_de_reposicion(
    cliente, estudiante, bibliotecario, categoria_libros, crear_material
):
    libro = crear_material(categoria_libros, "L-1")
    prestamo = prestar_directo(cliente, bibliotecario, estudiante, libro)
    assert devolver(cliente, bibliotecario, prestamo, (0, "perdido")).status_code == 200

    resumen = cliente.get(f"/api/multas/usuario/{estudiante.id}", headers=encabezados(bibliotecario)).json()
    assert resumen["restriccion"] is not None
    assert [(m["tipo"], m["motivo"], m["estado"]) for m in resumen["multas"]] == [
        ("reposicion", "perdido", "pendiente")
    ]


def test_devolver_en_buen_estado_no_multa(cliente, estudiante, bibliotecario, categoria_libros, crear_material):
    libro = crear_material(categoria_libros, "L-1")
    prestamo = prestar_directo(cliente, bibliotecario, estudiante, libro)
    devolver(cliente, bibliotecario, prestamo, (0, "bueno"))
    assert cliente.get("/api/multas/mias", headers=encabezados(estudiante)).json()["multas"] == []


def test_un_estudiante_no_puede_registrar_multas_ni_ver_las_de_otros(
    cliente, estudiante, otro_estudiante
):
    assert multar(cliente, estudiante, otro_estudiante).status_code == 403
    assert cliente.get(f"/api/multas/usuario/{otro_estudiante.id}", headers=encabezados(estudiante)).status_code == 403


def test_el_listado_de_usuarios_marca_a_los_multados(cliente, estudiante, otro_estudiante, bibliotecario):
    multar(cliente, bibliotecario, estudiante)
    filas = cliente.get("/api/usuarios/buscar", headers=encabezados(bibliotecario)).json()["items"]
    marcados = {f["username"]: f["multado"] for f in filas}
    assert marcados[estudiante.username] is True
    assert marcados[otro_estudiante.username] is False


def test_la_vista_central_lista_solo_las_multas_vigentes_y_se_puede_filtrar(
    cliente, estudiante, otro_estudiante, bibliotecario
):
    vigente = multar(cliente, bibliotecario, estudiante).json()
    cerrada = multar(cliente, bibliotecario, otro_estudiante).json()
    cliente.post(
        f"/api/multas/{cerrada['id']}/cumplir", json={"resolucion": "pago_costo", "monto": 150000},
        headers=encabezados(bibliotecario),
    )

    solo_vigentes = cliente.get("/api/multas/", headers=encabezados(bibliotecario)).json()
    assert [f["id"] for f in solo_vigentes["items"]] == [vigente["id"]]
    assert solo_vigentes["items"][0]["username"] == estudiante.username
    assert solo_vigentes["total"] == 1

    cumplidas = cliente.get(
        "/api/multas/", params={"vigentes": False, "estado": "cumplida"}, headers=encabezados(bibliotecario)
    ).json()
    assert [f["id"] for f in cumplidas["items"]] == [cerrada["id"]]

    buscada = cliente.get("/api/multas/", params={"q": "luis", "vigentes": False}, headers=encabezados(bibliotecario)).json()
    assert [f["id"] for f in buscada["items"]] == [cerrada["id"]]


def test_un_estudiante_no_ve_la_vista_central(cliente, estudiante):
    assert cliente.get("/api/multas/", headers=encabezados(estudiante)).status_code == 403


def test_una_suspension_que_llego_a_su_fecha_se_cierra_sola(
    cliente, estudiante, bibliotecario, categoria_libros, crear_material, reloj_prueba
):
    multar(cliente, bibliotecario, estudiante, tipo="suspension", motivo="retraso", dias=3)
    antes = cliente.get(f"/api/multas/usuario/{estudiante.id}", headers=encabezados(bibliotecario)).json()
    assert antes["multas"][0]["estado"] == "pendiente"

    reloj_prueba.avanzar(days=4)  # el sistema la cierra la primera vez que alguien consulta
    vista = cliente.get("/api/multas/?vigentes=false&estado=cumplida", headers=encabezados(bibliotecario)).json()

    assert vista["total"] == 1
    assert vista["items"][0]["estado"] == "cumplida"
    assert vista["items"][0]["resolucion"] == "vencio_el_plazo"
    assert cliente.get("/api/multas/", headers=encabezados(bibliotecario)).json()["total"] == 0


def test_una_reposicion_pendiente_no_se_cierra_con_el_tiempo(
    cliente, estudiante, bibliotecario, reloj_prueba
):
    multar(cliente, bibliotecario, estudiante)
    reloj_prueba.avanzar(days=400)

    vigentes = cliente.get("/api/multas/", headers=encabezados(bibliotecario)).json()

    assert vigentes["total"] == 1 and vigentes["items"][0]["estado"] == "pendiente"


def test_pagar_el_costo_acepta_el_monto_opcional(cliente, estudiante, bibliotecario):
    multa = multar(cliente, bibliotecario, estudiante, tipo="reposicion", motivo="perdido").json()
    url = f"/api/multas/{multa['id']}/cumplir"

    en_cero = cliente.post(url, json={"resolucion": "pago_costo", "monto": 0}, headers=encabezados(bibliotecario))
    assert en_cero.status_code == 422

    pagada = cliente.post(
        url, json={"resolucion": "pago_costo", "monto": 85000}, headers=encabezados(bibliotecario)
    )
    assert pagada.status_code == 200
    assert float(pagada.json()["monto_pagado"]) == 85000


def test_pagar_el_costo_sin_monto_es_valido(cliente, estudiante, bibliotecario):
    multa = multar(cliente, bibliotecario, estudiante, tipo="reposicion", motivo="perdido").json()
    r = cliente.post(
        f"/api/multas/{multa['id']}/cumplir", json={"resolucion": "pago_costo"},
        headers=encabezados(bibliotecario),
    )
    assert r.status_code == 200
    assert r.json()["monto_pagado"] is None


def test_el_monto_solo_se_guarda_si_se_pago(cliente, estudiante, bibliotecario):
    multa = multar(cliente, bibliotecario, estudiante, tipo="reposicion", motivo="perdido").json()

    cumplida = cliente.post(
        f"/api/multas/{multa['id']}/cumplir",
        json={"resolucion": "entrego_nuevo", "monto": 5000},
        headers=encabezados(bibliotecario),
    )

    assert cumplida.status_code == 200
    assert cumplida.json()["monto_pagado"] is None
