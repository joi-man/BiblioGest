"""Los archivos exportados respetan los filtros y el orden de la pantalla, y el filtro de multados."""
from tests.conftest import _crear_usuario, encabezados
from tests.test_multas import multar
from tests.test_devoluciones_y_vencimientos import prestar_directo


def _lineas(respuesta):
    texto = respuesta.content.decode("utf-8-sig")
    return [l for l in texto.splitlines() if l.strip()]


def test_usuarios_se_filtran_por_multados_y_el_filtro_viaja_a_la_exportacion(
    cliente, db, admin, bibliotecario, estudiante, otro_estudiante
):
    multar(cliente, bibliotecario, estudiante)
    h = encabezados(admin)

    con = cliente.get("/api/usuarios/buscar?multado=true", headers=h).json()
    sin = cliente.get("/api/usuarios/buscar?multado=false", headers=h).json()
    todos = cliente.get("/api/usuarios/buscar", headers=h).json()

    assert [u["id"] for u in con["items"]] == [str(estudiante.id)]
    assert str(estudiante.id) not in [u["id"] for u in sin["items"]]
    assert con["total"] + sin["total"] == todos["total"]

    archivo = cliente.get("/api/usuarios/exportar?formato=csv&multado=true", headers=h)
    texto = "\n".join(_lineas(archivo))
    assert estudiante.username in texto
    assert otro_estudiante.username not in texto


def test_una_multa_cumplida_o_vencida_ya_no_cuenta_como_multado(
    cliente, admin, bibliotecario, estudiante
):
    multa = multar(cliente, bibliotecario, estudiante).json()
    cliente.post(
        f"/api/multas/{multa['id']}/cumplir",
        json={"resolucion": "entrego_nuevo"},
        headers=encabezados(bibliotecario),
    )

    con = cliente.get("/api/usuarios/buscar?multado=true", headers=encabezados(admin)).json()

    assert con["items"] == []


def test_la_exportacion_de_usuarios_y_materiales_respeta_el_orden(
    cliente, db, admin, categoria_libros, crear_material
):
    _crear_usuario(db, "zeta", "estudiante", "D-900")
    _crear_usuario(db, "alfa", "estudiante", "D-100")
    crear_material(categoria_libros, "B-2", titulo="Beta")
    crear_material(categoria_libros, "A-1", titulo="Alfa")
    h = encabezados(admin)

    usuarios = _lineas(cliente.get("/api/usuarios/exportar?formato=csv&orden=documento&direccion=desc", headers=h))
    materiales = _lineas(cliente.get("/api/materiales/exportar?formato=csv&orden=titulo&direccion=desc", headers=h))

    assert usuarios.index(next(l for l in usuarios if "D-900" in l)) < usuarios.index(
        next(l for l in usuarios if "D-100" in l)
    )
    assert materiales.index(next(l for l in materiales if "Beta" in l)) < materiales.index(
        next(l for l in materiales if "Alfa" in l)
    )


def test_autores_multas_y_bitacora_se_exportan_con_sus_filtros(
    cliente, admin, bibliotecario, estudiante, otro_estudiante
):
    multar(cliente, bibliotecario, estudiante)
    multar(cliente, bibliotecario, otro_estudiante)
    h = encabezados(admin)

    multas = _lineas(cliente.get(f"/api/multas/exportar?formato=csv&q={estudiante.username}", headers=h))
    bitacora = cliente.get("/api/bitacora/exportar?formato=csv&accion=MULTA_CREADA", headers=h)
    autores = cliente.get("/api/autores/exportar?formato=csv", headers=h)
    filtrada = cliente.get("/api/bitacora/exportar?formato=csv&orden=detalles", headers=h)

    assert any(estudiante.nombre in l for l in multas)
    assert not any(otro_estudiante.nombre in l for l in multas)
    assert bitacora.status_code == 200
    assert "Multa creada" in "\n".join(_lineas(bitacora))
    assert autores.status_code == 200
    assert filtrada.status_code == 400  # una columna que no se puede ordenar se rechaza


def test_los_prestamos_se_exportan_con_los_filtros_de_la_pantalla(
    cliente, admin, estudiante, otro_estudiante, categoria_libros, crear_material
):
    prestar_directo(cliente, admin, estudiante, crear_material(categoria_libros, "P-1"))
    prestar_directo(cliente, admin, otro_estudiante, crear_material(categoria_libros, "P-2"))
    h = encabezados(admin)

    todos = _lineas(cliente.get("/api/prestamos/exportar?formato=csv", headers=h))
    uno = _lineas(cliente.get(f"/api/prestamos/exportar?formato=csv&q={estudiante.username}", headers=h))
    pdf = cliente.get("/api/prestamos/exportar?formato=pdf&estado=activo", headers=h)

    assert len(uno) < len(todos)
    assert any("P-1" in l for l in uno) and not any("P-2" in l for l in uno)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
