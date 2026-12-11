"""Politica de contrasenas: se exige al fijar una contrasena, no al iniciar sesion."""
import pytest

from app.core.politica_contrasena import incumplimientos
from tests.conftest import encabezados


@pytest.mark.parametrize(
    "contrasena",
    ["Abcdef1-", "Segura-123", "Clave#12345", "Una frase Larga 1!"],
)
def test_contrasenas_validas(contrasena):
    assert incumplimientos(contrasena) == []


@pytest.mark.parametrize(
    "contrasena, falta",
    [
        ("Ab1-", "8 caracteres"),
        ("Abcdefg1", "simbolo"),
        ("abcdef1-", "mayuscula"),
        ("ABCDEF1-", "minuscula"),
        ("Abcdefg-", "numero"),
        (" Abcdef1-", "espacios"),
        ("Aa1-" + "x" * 70, "72"),
    ],
)
def test_contrasenas_invalidas(contrasena, falta):
    assert any(falta in regla for regla in incumplimientos(contrasena))


def test_cambiar_contrasena_rechaza_una_debil(cliente, admin):
    respuesta = cliente.post(
        "/api/auth/cambiar-contrasena",
        headers=encabezados(admin),
        json={"contrasena_actual": "Clave12345", "nueva_contrasena": "abcdefgh"},
    )
    assert respuesta.status_code == 422
    assert "mayuscula" in str(respuesta.json())


def test_crear_usuario_rechaza_una_contrasena_debil(cliente, admin):
    respuesta = cliente.post(
        "/api/usuarios/",
        headers=encabezados(admin),
        json={
            "username": "nuevo1", "correo_electronico": "n1@prueba.com",
            "numero_documento": "998877", "nombre": "N", "apellido": "U",
            "rol": "estudiante", "contrasena": "123456",
        },
    )
    assert respuesta.status_code == 422
