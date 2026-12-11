"""El limite de materiales por persona se configura desde la aplicacion (solo administradores)."""
from tests.conftest import encabezados
from tests.test_flujo_prestamos import solicitar


def poner_limite(cliente, usuario, valor):
    return cliente.put(
        "/api/ajustes/prestamos", json={"max_prestamos_activos": valor}, headers=encabezados(usuario)
    )


def test_por_defecto_el_limite_es_el_de_la_configuracion(cliente, bibliotecario):
    respuesta = cliente.get("/api/ajustes/prestamos", headers=encabezados(bibliotecario))
    assert respuesta.json() == {"max_prestamos_activos": 3}


def test_solo_un_administrador_cambia_el_limite(cliente, admin, bibliotecario, estudiante):
    assert poner_limite(cliente, bibliotecario, 5).status_code == 403
    assert poner_limite(cliente, estudiante, 5).status_code == 403
    assert poner_limite(cliente, admin, 5).status_code == 200
    assert cliente.get("/api/ajustes/prestamos", headers=encabezados(bibliotecario)).json() == {
        "max_prestamos_activos": 5
    }


def test_el_limite_debe_ser_razonable(cliente, admin):
    assert poner_limite(cliente, admin, 0).status_code == 422
    assert poner_limite(cliente, admin, 99).status_code == 422


def test_el_limite_elegido_se_aplica_al_pedir_materiales(
    cliente, admin, estudiante, categoria_libros, crear_material
):
    libros = [crear_material(categoria_libros, f"L-{i}") for i in range(3)]
    poner_limite(cliente, admin, 2)

    assert solicitar(cliente, estudiante, libros[0], libros[1]).status_code == 201
    rechazada = solicitar(cliente, estudiante, libros[2])
    assert rechazada.status_code == 409
    assert "maximo de 2" in rechazada.json()["detail"]

    poner_limite(cliente, admin, 3)
    assert solicitar(cliente, estudiante, libros[2]).status_code == 201


def test_cambiar_el_limite_queda_en_la_bitacora(cliente, db, admin):
    from app.modelos.bitacora import BitacoraAccion

    poner_limite(cliente, admin, 4)
    accion = db.query(BitacoraAccion).filter_by(accion="AJUSTE_CAMBIADO").one()
    assert accion.detalles == {"clave": "max_prestamos_activos", "antes": 3, "despues": 4}
