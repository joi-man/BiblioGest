"""Seguridad de la configuracion del servidor, la version de la API y el CORS."""
import re
from pathlib import Path

import pytest

from app.core import arranque_seguro
from app.core.config import Configuracion

SECRETO_BUENO = "a" * 40


def config(**cambios) -> Configuracion:
    return Configuracion(_env_file=None, **cambios)


def test_en_desarrollo_se_acepta_la_clave_de_ejemplo():
    arranque_seguro.verificar(config(), entorno={})


def test_en_produccion_no_arranca_con_la_clave_de_ejemplo():
    with pytest.raises(arranque_seguro.ConfiguracionInsegura, match="SECRETO_JWT"):
        arranque_seguro.verificar(config(ENTORNO="produccion"), entorno={})


def test_render_cuenta_como_produccion():
    with pytest.raises(arranque_seguro.ConfiguracionInsegura):
        arranque_seguro.verificar(config(), entorno={"RENDER": "true"})


def test_en_produccion_una_clave_corta_no_sirve():
    with pytest.raises(arranque_seguro.ConfiguracionInsegura, match="al menos"):
        arranque_seguro.verificar(config(ENTORNO="produccion", SECRETO_JWT="corta"), entorno={})


def test_en_produccion_una_clave_larga_arranca():
    arranque_seguro.verificar(config(ENTORNO="produccion", SECRETO_JWT=SECRETO_BUENO), entorno={})


def test_el_ejecutable_de_escritorio_no_exige_clave_de_produccion():
    arranque_seguro.verificar(config(MODO_APLICACION="local", ENTORNO="produccion"), entorno={})


def test_en_produccion_el_comodin_de_cors_se_ignora():
    c = config(ENTORNO="produccion", SECRETO_JWT=SECRETO_BUENO, ORIGENES_PERMITIDOS="*,https://web.test")

    assert arranque_seguro.origenes_permitidos(c, entorno={}) == ["https://web.test"]
    assert arranque_seguro.regex_de_origenes(c, entorno={}) is not None


def test_fuera_de_produccion_cors_sigue_abierto():
    c = config(ORIGENES_PERMITIDOS="*")

    assert arranque_seguro.origenes_permitidos(c, entorno={}) == ["*"]
    assert arranque_seguro.regex_de_origenes(c, entorno={}) is None


def test_el_patron_acepta_la_web_y_el_desarrollo_pero_no_a_un_extrano():
    patron = re.compile(arranque_seguro.PATRON_ORIGENES_CONOCIDOS)

    assert patron.match("https://bibliogest-dusky.vercel.app")
    assert patron.match("http://localhost:5555")
    assert not patron.match("https://bibliogest.evil.com")
    assert not patron.match("https://otro-sitio.vercel.app")


def test_la_version_de_la_api_es_la_de_la_aplicacion():
    pubspec = Path(__file__).resolve().parents[2] / "frontend" / "pubspec.yaml"
    if not pubspec.exists():
        pytest.skip("sin el proyecto Flutter al lado")
    version = re.search(r"^version:\s*([\d.]+)", pubspec.read_text(encoding="utf-8"), re.M).group(1)

    assert Configuracion(_env_file=None).VERSION == version
