"""Recuperacion de cuentas: el codigo verifica la identidad, vence y es de un solo uso."""
from datetime import datetime, timedelta

from sqlalchemy import select

from app.modelos.codigo_recuperacion import CodigoRecuperacion
from app.servicios import recuperacion_servicio as recuperacion


def pedir(db, usuario):
    _, codigo = recuperacion.solicitar_codigo(db, usuario.correo_electronico)
    return codigo


def restablecer(db, usuario, codigo, clave="NuevaClave1"):
    return recuperacion.restablecer_contrasena(db, usuario.correo_electronico, codigo, clave)


def test_el_codigo_tiene_seis_digitos_y_no_se_guarda_en_claro(db, estudiante):
    codigo = pedir(db, estudiante)

    assert len(codigo) == 6 and codigo.isdigit()
    registro = db.execute(select(CodigoRecuperacion)).scalar_one()
    assert registro.codigo_hash != codigo


def test_con_el_codigo_correcto_se_cambia_la_contrasena(cliente, db, estudiante):
    codigo = pedir(db, estudiante)

    assert restablecer(db, estudiante, codigo) is True

    entrar = cliente.post(
        "/api/auth/login", json={"correo_o_usuario": estudiante.username, "contrasena": "NuevaClave1"}
    )
    assert entrar.status_code == 200


def test_un_codigo_incorrecto_no_cambia_nada(db, estudiante):
    pedir(db, estudiante)

    assert restablecer(db, estudiante, "000000x") is False


def test_el_codigo_es_de_un_solo_uso(db, estudiante):
    codigo = pedir(db, estudiante)
    assert restablecer(db, estudiante, codigo) is True

    assert restablecer(db, estudiante, codigo, "OtraClave22") is False


def test_el_codigo_vence_a_los_15_minutos(db, estudiante):
    codigo = pedir(db, estudiante)
    registro = db.execute(select(CodigoRecuperacion)).scalar_one()
    assert registro.expira_en - datetime.utcnow() <= timedelta(minutes=15)

    registro.expira_en = datetime.utcnow() - timedelta(seconds=1)
    db.commit()

    assert restablecer(db, estudiante, codigo) is False


def test_tras_cinco_intentos_fallidos_el_codigo_deja_de_servir(db, estudiante):
    codigo = pedir(db, estudiante)
    for _ in range(5):
        assert restablecer(db, estudiante, "abcdef") is False

    assert restablecer(db, estudiante, codigo) is False


def test_un_codigo_nuevo_invalida_el_anterior(db, estudiante):
    viejo = pedir(db, estudiante)
    nuevo = pedir(db, estudiante)

    assert restablecer(db, estudiante, viejo) is False
    assert restablecer(db, estudiante, nuevo) is True


def test_una_cuenta_suspendida_no_recibe_codigo(db, estudiante):
    estudiante.activo = False
    db.commit()

    assert recuperacion.solicitar_codigo(db, estudiante.correo_electronico) is None


# ---------------------------------------------------------- limites por la API
def _probar(cliente, correo, codigo):
    return cliente.post(
        "/api/auth/restablecer-contrasena",
        json={"correo": correo, "codigo": codigo, "nueva_contrasena": "NuevaClave1"},
    )


def _codigo_distinto(codigo):
    return "000000" if codigo != "000000" else "111111"


def test_cada_codigo_erroneo_avisa_cuantos_intentos_quedan(cliente, db, estudiante):
    malo = _codigo_distinto(pedir(db, estudiante))

    primero = _probar(cliente, estudiante.correo_electronico, malo)
    for _ in range(2):
        _probar(cliente, estudiante.correo_electronico, malo)
    cuarto = _probar(cliente, estudiante.correo_electronico, malo)

    assert primero.status_code == 400 and "Te quedan 4 intentos" in primero.json()["detail"]
    assert "Te queda 1 intento." in cuarto.json()["detail"]


def test_el_quinto_codigo_erroneo_bloquea_aunque_luego_sea_correcto(cliente, db, estudiante):
    codigo = pedir(db, estudiante)
    malo = _codigo_distinto(codigo)
    for _ in range(4):
        _probar(cliente, estudiante.correo_electronico, malo)

    quinto = _probar(cliente, estudiante.correo_electronico, malo)
    correcto = _probar(cliente, estudiante.correo_electronico, codigo)

    assert quinto.status_code == 429 and "bloqueado" in quinto.json()["detail"]
    assert correcto.status_code == 429
    db.expire_all()
    assert db.execute(select(CodigoRecuperacion)).scalar_one().usado is True


def test_un_correo_inexistente_se_bloquea_igual_para_no_revelar_cuentas(cliente):
    respuestas = [_probar(cliente, "nadie@prueba.com", "123456").status_code for _ in range(5)]

    assert respuestas == [400, 400, 400, 400, 429]


def test_pedir_un_codigo_nuevo_devuelve_los_intentos(cliente, estudiante, monkeypatch):
    from app.servicios import email_servicio

    enviados = []
    monkeypatch.setattr(email_servicio, "enviar_correo", lambda d, a, cuerpo: enviados.append(cuerpo) or True)
    for _ in range(5):
        _probar(cliente, estudiante.correo_electronico, "123456")

    cliente.post("/api/auth/olvide-contrasena", json={"correo": estudiante.correo_electronico})
    nuevo = enviados[-1].split("es: ")[1][:6]

    assert _probar(cliente, estudiante.correo_electronico, nuevo).status_code == 200


def test_no_se_pueden_pedir_codigos_sin_limite(cliente):
    pedidos = [
        cliente.post("/api/auth/olvide-contrasena", json={"correo": "nadie@prueba.com"}).status_code
        for _ in range(4)
    ]

    assert pedidos == [200, 200, 200, 429]
