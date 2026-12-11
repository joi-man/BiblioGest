"""Copias locales y paso entre trabajar en local y con servidor."""
from datetime import timedelta

import pytest
from sqlalchemy import select

from app.core import reloj
from app.modelos import Categoria, Usuario
from app.sync import copias
from app.sync.cliente_central import ErrorSinConexion
from tests.ayudas_sync import CLAVE_ADMIN, crear_equipo, crear_servidor, crear_usuario

ADMIN_LOCAL = {
    "username": "bibliotecaria",
    "correo_electronico": "bib@escuela.edu",
    "numero_documento": "1234567",
    "nombre": "Marta",
    "apellido": "Gomez",
    "contrasena": "Segura-123",
}


@pytest.fixture()
def servidor(tmp_path):
    servidor = crear_servidor(tmp_path)
    with servidor.sesion() as db:
        crear_usuario(db, "admin", "admin", "D-1")
        db.add(Categoria(nombre="De la nube"))
        db.commit()
    return servidor


@pytest.fixture()
def equipo(tmp_path, servidor):
    """Equipo que empezo a usarse en local, con un usuario que no existe en la nube."""
    carpeta = tmp_path / "equipo"
    carpeta.mkdir()
    equipo = crear_equipo(carpeta, "local", servidor, url=None)
    equipo.http.post("/api/local/configurar-solo-local", json=ADMIN_LOCAL)
    sesion = _sesion(equipo, "bibliotecaria", "Segura-123")
    equipo.http.post("/api/categorias/", json={"nombre": "Solo local"}, headers=sesion)
    return equipo


def _sesion(equipo, usuario, clave):
    r = equipo.http.post("/api/auth/login", json={"correo_o_usuario": usuario, "contrasena": clave})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _local(equipo):
    return _sesion(equipo, "bibliotecaria", "Segura-123")


def _nube(equipo):
    return _sesion(equipo, "admin", CLAVE_ADMIN)


def _conectar(equipo, usuario="admin", clave=CLAVE_ADMIN):
    return equipo.http.post(
        "/api/local/conectar",
        json={"servidor_url": "http://central", "usuario": usuario, "contrasena": clave, "reemplazar_datos_locales": True},
        headers=_local(equipo),
    )


def _categorias(equipo):
    with equipo.sesion() as db:
        return {c.nombre for c in db.execute(select(Categoria)).scalars()}


def _usuarios(equipo):
    with equipo.sesion() as db:
        return {u.username for u in db.execute(select(Usuario)).scalars()}


def _copias(equipo, sesion):
    return equipo.http.get("/api/local/copias", headers=sesion).json()


def test_guardar_una_copia_a_mano(equipo):
    r = equipo.http.post("/api/local/copias", headers=_local(equipo))

    assert r.status_code == 200
    assert r.json()["motivo"] == "manual" and r.json()["usuarios"] == 1
    assert len(_copias(equipo, _local(equipo))["copias"]) == 1


def test_un_usuario_local_conecta_con_una_cuenta_de_la_nube(equipo):
    assert _conectar(equipo).status_code == 200

    assert _usuarios(equipo) == {"admin"}
    assert _categorias(equipo) == {"De la nube"}  # lo local no se mezcla ni se sube
    datos = _copias(equipo, _nube(equipo))
    assert datos["copia_local_previa"] is not None


def test_lo_local_no_se_envia_al_servidor(equipo, servidor):
    _conectar(equipo)
    equipo.motor.sincronizar()

    with servidor.sesion() as db:
        assert {c.nombre for c in db.execute(select(Categoria)).scalars()} == {"De la nube"}


def test_conectar_con_el_usuario_local_explica_el_problema_y_no_toca_nada(equipo):
    r = _conectar(equipo, usuario="bibliotecaria", clave="Segura-123")

    assert r.status_code == 400 and "no existen allí" in r.json()["detail"]
    assert _usuarios(equipo) == {"bibliotecaria"}


def test_si_la_descarga_falla_el_equipo_queda_como_estaba(equipo, monkeypatch):
    def _cortar(*args, **kwargs):
        raise ErrorSinConexion("se corto la red")

    monkeypatch.setattr("app.sync.descarga.descargar_cambios", _cortar)

    r = _conectar(equipo)

    assert r.status_code == 502
    assert _usuarios(equipo) == {"bibliotecaria"} and "Solo local" in _categorias(equipo)
    assert equipo.http.get("/api/local/estado").json()["servidor_url"] is None
    _local(equipo)  # el usuario local puede seguir entrando


def test_desconectar_siguiendo_con_los_datos_del_servidor(equipo):
    _conectar(equipo)

    r = equipo.http.post("/api/local/desconectar", json={"volver_a_locales": False}, headers=_nube(equipo))

    assert r.status_code == 200 and r.json()["servidor_url"] is None
    assert _categorias(equipo) == {"De la nube"}


def test_desconectar_volviendo_a_los_datos_locales(equipo):
    _conectar(equipo)

    r = equipo.http.post("/api/local/desconectar", json={"volver_a_locales": True}, headers=_nube(equipo))

    assert r.status_code == 200 and r.json()["servidor_url"] is None
    assert _usuarios(equipo) == {"bibliotecaria"} and "Solo local" in _categorias(equipo)
    _local(equipo)


def test_conectado_no_se_puede_restaurar_una_copia(equipo):
    _conectar(equipo)
    sesion = _nube(equipo)
    previa = _copias(equipo, sesion)["copia_local_previa"]

    r = equipo.http.post(f"/api/local/copias/{previa}/restaurar", headers=sesion)

    assert r.status_code == 409 and "Desconecta" in r.json()["detail"]
    assert _usuarios(equipo) == {"admin"}


def test_desconectado_se_puede_restaurar_y_antes_se_guarda_lo_actual(equipo):
    _conectar(equipo)
    equipo.http.post("/api/local/desconectar", headers=_nube(equipo))
    sesion = _nube(equipo)
    previa = _copias(equipo, sesion)["copia_local_previa"]

    r = equipo.http.post(f"/api/local/copias/{previa}/restaurar", headers=sesion)

    assert r.status_code == 200 and r.json()["servidor_url"] is None
    assert _usuarios(equipo) == {"bibliotecaria"}
    motivos = [c["motivo"] for c in _copias(equipo, _local(equipo))["copias"]]
    assert "antes_de_restaurar" in motivos


def test_exportar_e_importar_una_copia(equipo, tmp_path):
    sesion = _local(equipo)
    copia = equipo.http.post("/api/local/copias", headers=sesion).json()
    destino = tmp_path / "usb.db"

    exportada = equipo.http.post(
        f"/api/local/copias/{copia['id']}/exportar", json={"destino": str(destino)}, headers=sesion
    )
    importada = equipo.http.post("/api/local/copias/importar", json={"ruta": str(destino)}, headers=sesion)

    assert exportada.status_code == 204 and destino.exists()
    assert importada.status_code == 200 and importada.json()["motivo"] == "importada"


def test_importar_un_archivo_cualquiera_se_rechaza(equipo, tmp_path):
    basura = tmp_path / "foto.db"
    basura.write_bytes(b"esto no es una base")

    r = equipo.http.post("/api/local/copias/importar", json={"ruta": str(basura)}, headers=_local(equipo))

    assert r.status_code == 400


def test_la_copia_periodica_respeta_las_horas_elegidas(equipo, monkeypatch):
    inicio = reloj.ahora_utc()
    with equipo.sesion() as db:
        monkeypatch.setattr(reloj, "ahora_utc", lambda: inicio)
        assert copias.crear_programada_si_toca(db, 6) is not None
        monkeypatch.setattr(reloj, "ahora_utc", lambda: inicio + timedelta(hours=5))
        assert copias.crear_programada_si_toca(db, 6) is None
        monkeypatch.setattr(reloj, "ahora_utc", lambda: inicio + timedelta(hours=7))
        assert copias.crear_programada_si_toca(db, 6) is not None
        assert copias.crear_programada_si_toca(db, 0) is None


def test_se_conservan_las_manuales_y_solo_las_ultimas_automaticas(equipo):
    with equipo.sesion() as db:
        copias.crear(db, copias.MANUAL)
        for _ in range(13):
            copias.crear(db, copias.PROGRAMADA)
        motivos = [c["motivo"] for c in copias.listar(db)]

    assert motivos.count("programada") == 10 and motivos.count("manual") == 1


def test_las_horas_entre_copias_se_guardan(equipo):
    sesion = _local(equipo)

    assert equipo.http.get("/api/local/ajustes", headers=sesion).json() == {"copia_cada_horas": 24}
    equipo.http.put("/api/local/ajustes", json={"copia_cada_horas": 6}, headers=sesion)

    assert equipo.http.get("/api/local/ajustes", headers=sesion).json() == {"copia_cada_horas": 6}


def test_solo_un_administrador_maneja_las_copias(equipo):
    with equipo.sesion() as db:
        crear_usuario(db, "auxiliar", "bibliotecario", "D-77")

    r = equipo.http.get("/api/local/copias", headers=_sesion(equipo, "auxiliar", CLAVE_ADMIN))

    assert r.status_code == 403
