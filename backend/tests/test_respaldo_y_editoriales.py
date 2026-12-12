"""Respaldo descargable (solo admin) y mantenimiento de editoriales."""
import gzip
import json

from tests.conftest import encabezados


def test_el_administrador_descarga_un_respaldo_con_todas_las_tablas(cliente, admin, categoria_libros, crear_material):
    crear_material(categoria_libros, "R-1")
    r = cliente.get("/api/respaldo/", headers=encabezados(admin))
    assert r.status_code == 200
    assert "respaldo_bibliogest_" in r.headers["content-disposition"]

    datos = json.loads(gzip.decompress(r.content))
    assert datos["sistema"] == "BiblioGest"
    assert len(datos["tablas"]["materiales"]) == 1
    assert any(u["username"] == admin.username for u in datos["tablas"]["usuarios"])
    assert "codigos_recuperacion" not in datos["tablas"]


def test_el_respaldo_es_solo_para_administradores(cliente, bibliotecario, estudiante):
    assert cliente.get("/api/respaldo/", headers=encabezados(bibliotecario)).status_code == 403
    assert cliente.get("/api/respaldo/", headers=encabezados(estudiante)).status_code == 403
    assert cliente.get("/api/respaldo/").status_code in (401, 403)


def test_las_editoriales_se_listan_con_su_cantidad_y_se_unen(cliente, admin, bibliotecario, db, categoria_libros, crear_material):
    a = crear_material(categoria_libros, "E-1")
    b = crear_material(categoria_libros, "E-2")
    c = crear_material(categoria_libros, "E-3")
    a.editorial, b.editorial, c.editorial = "Planeta", "Editorial Planeta", "Planeta"
    db.commit()

    lista = cliente.get("/api/editoriales/", headers=encabezados(bibliotecario)).json()
    assert {e["nombre"]: e["materiales"] for e in lista} == {"Planeta": 2, "Editorial Planeta": 1}

    r = cliente.put(
        "/api/editoriales/",
        json={"actual": "Planeta", "nuevo": "Editorial Planeta"},
        headers=encabezados(admin),
    )
    assert r.status_code == 200 and r.json()["materiales_actualizados"] == 2
    lista = cliente.get("/api/editoriales/", headers=encabezados(admin)).json()
    assert lista == [{"nombre": "Editorial Planeta", "materiales": 3}]


def test_renombrar_exige_administrador_y_editorial_existente(cliente, admin, bibliotecario):
    cuerpo = {"actual": "No existe", "nuevo": "Otra"}
    assert cliente.put("/api/editoriales/", json=cuerpo, headers=encabezados(bibliotecario)).status_code == 403
    assert cliente.put("/api/editoriales/", json=cuerpo, headers=encabezados(admin)).status_code == 404
    vacio = {"actual": "X", "nuevo": "   "}
    assert cliente.put("/api/editoriales/", json=vacio, headers=encabezados(admin)).status_code in (400, 422)
