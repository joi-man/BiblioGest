"""El bibliotecario gestiona categorias y cuentas de estudiante, como dice el manual."""
from tests.conftest import encabezados

_DATOS = {"nombre": "Nora", "apellido": "Paz", "contrasena": "Clave-1234"}


def _alta(cliente, actor, username, rol, documento):
    return cliente.post("/api/usuarios/", headers=encabezados(actor), json={
        **_DATOS, "username": username, "correo_electronico": f"{username}@prueba.com",
        "numero_documento": documento, "rol": rol})


def test_cuentas(cliente, admin, bibliotecario, estudiante):
    def editar(objetivo, **datos):
        return cliente.put(f"/api/usuarios/{objetivo.id}", headers=encabezados(bibliotecario), json=datos).status_code

    assert _alta(cliente, bibliotecario, "nora", "estudiante", "900").status_code == 201
    assert _alta(cliente, bibliotecario, "jefa", "admin", "901").status_code == 403
    assert editar(estudiante, nombre="Anita", activo=False) == 200
    assert editar(estudiante, rol="admin") == 403
    assert editar(admin, activo=False) == 403
    assert editar(bibliotecario, rol="admin") == 403
    assert cliente.delete(f"/api/usuarios/{estudiante.id}", headers=encabezados(bibliotecario)).status_code == 403


def test_categorias(cliente, bibliotecario, estudiante):
    creada = cliente.post("/api/categorias/", headers=encabezados(bibliotecario), json={"nombre": "Tesis"})
    assert creada.status_code == 201
    ruta = f"/api/categorias/{creada.json()['id']}"
    assert cliente.put(ruta, headers=encabezados(bibliotecario), json={"nombre": "Tesinas"}).status_code == 200
    assert cliente.delete(ruta, headers=encabezados(bibliotecario)).status_code == 200
    assert cliente.post("/api/categorias/", headers=encabezados(estudiante), json={"nombre": "X"}).status_code == 403
