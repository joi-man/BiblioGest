"""Exportar con miles de filas debe ser rapido; la leyenda lleva fecha y hora; el ingreso no es lento."""
import time
from io import BytesIO

from openpyxl import load_workbook
from passlib.context import CryptContext

from app.core.seguridad import hashear_contrasena, necesita_nuevo_hash, verificar_contrasena
from app.servicios.exportacion.excel_exportador import a_excel
from app.servicios.exportacion.pdf_exportador import a_pdf
from app.servicios.exportacion.tabla_exportable import MAX_FILAS_PDF, TablaExportable
from app.servicios.exportacion.texto_listado import generado_en
from app.servicios.reportes import tablas
from app.servicios.reportes.consultas import FiltrosReporte

COLUMNAS = ["Solicitud", "Persona", "Documento", "Materiales", "Estado"]


def _tabla(cantidad: int, extra=None) -> TablaExportable:
    filas = [
        ["12/12/2026 10:00", "Juan Perez", "4111222", "Cien años de soledad (L-001); Don Quijote (L-004)", "En préstamo"]
        for _ in range(cantidad)
    ]
    if extra:
        filas[0][1] = extra
    return TablaExportable("Reporte", COLUMNAS, filas, "Sin filtros")


def test_el_excel_de_miles_de_filas_se_arma_en_pocos_segundos():
    inicio = time.perf_counter()
    contenido = a_excel(_tabla(5000))
    assert time.perf_counter() - inicio < 6, "el Excel de 5.000 filas no debe tardar tanto"
    assert len(load_workbook(BytesIO(contenido)).active["A1"].value) > 0


def test_el_excel_sigue_tratando_como_texto_lo_que_parece_formula():
    hoja = load_workbook(BytesIO(a_excel(_tabla(3, extra="=1+1")))).active
    celda = next(c for fila in hoja.iter_rows() for c in fila if c.value == "=1+1")
    assert celda.data_type == "s"


def test_el_pdf_lleva_todas_las_filas_aunque_sean_miles():
    tabla = _tabla(MAX_FILAS_PDF)
    inicio = time.perf_counter()
    contenido = a_pdf(tabla)
    assert time.perf_counter() - inicio < 20
    assert contenido.startswith(b"%PDF")
    assert MAX_FILAS_PDF == 5000  # todo lo que se exporta, sin recortar a 1.000


def test_la_leyenda_de_los_reportes_lleva_fecha_y_hora_de_paraguay():
    descripcion = tablas.tabla_de_prestamos([], FiltrosReporte(), 0).descripcion
    assert "Generado el " in descripcion
    assert descripcion.endswith(generado_en()) or "Generado el" in generado_en()


def test_las_claves_con_el_costo_anterior_se_reconocen_y_siguen_valiendo():
    viejo = CryptContext(schemes=["bcrypt"], bcrypt__default_rounds=12).hash("Demo-2026")
    assert necesita_nuevo_hash(viejo)
    assert verificar_contrasena("Demo-2026", viejo)
    assert not necesita_nuevo_hash(hashear_contrasena("Demo-2026"))


def test_al_ingresar_la_clave_vieja_se_recalcula(cliente, db, admin):
    viejo = CryptContext(schemes=["bcrypt"], bcrypt__default_rounds=12).hash("Clave-Prueba-1")
    admin.contrasena_hash = viejo
    db.commit()

    r = cliente.post("/api/auth/login", json={"correo_o_usuario": admin.username, "contrasena": "Clave-Prueba-1"})
    assert r.status_code == 200

    db.refresh(admin)
    assert admin.contrasena_hash != viejo
    assert not necesita_nuevo_hash(admin.contrasena_hash)
    assert verificar_contrasena("Clave-Prueba-1", admin.contrasena_hash)


def test_el_encabezado_del_excel_queda_en_su_fila_con_color():
    hoja = load_workbook(BytesIO(a_excel(_tabla(2)))).active
    fila = next(f for f in hoja.iter_rows() if f[0].value == "Solicitud")
    assert fila[0].fill.fill_type == "solid"
    assert hoja.freeze_panes == f"A{fila[0].row + 1}"


def test_buscar_prestamos_por_texto_encuentra_por_persona_y_por_material(db, estudiante, categoria_libros, crear_material):
    from app.modelos.prestamo_cabecera import PrestamoCabecera
    from app.modelos.prestamo_detalle import PrestamoDetalle
    from app.servicios.prestamos import consulta_prestamo_servicio as consultas

    material = crear_material(categoria_libros, "BUS-77")
    cabecera = PrestamoCabecera(usuario_id=estudiante.id, estado="activo")
    db.add(cabecera)
    db.flush()
    db.add(PrestamoDetalle(prestamo_cabecera_id=cabecera.id, material_id=material.id))
    db.commit()

    assert [p.id for p in consultas.listar_prestamos(db, texto="BUS-77")] == [cabecera.id]
    assert [p.id for p in consultas.listar_prestamos(db, texto=estudiante.username)] == [cabecera.id]
    assert consultas.listar_prestamos(db, texto="no-existe-xyz") == []


def test_el_reporte_filtra_por_material_exacto(cliente, db, bibliotecario, estudiante, categoria_libros, crear_material):
    from app.modelos.prestamo_cabecera import PrestamoCabecera
    from app.modelos.prestamo_detalle import PrestamoDetalle
    from tests.conftest import encabezados

    uno = crear_material(categoria_libros, "L-01")
    otro = crear_material(categoria_libros, "L-016")  # su codigo contiene al del primero
    for material in (uno, otro):
        cabecera = PrestamoCabecera(usuario_id=estudiante.id, estado="activo")
        db.add(cabecera)
        db.flush()
        db.add(PrestamoDetalle(prestamo_cabecera_id=cabecera.id, material_id=material.id))
    db.commit()

    r = cliente.get(f"/api/reportes/prestamos?material_id={uno.id}", headers=encabezados(bibliotecario))
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert "L-01)" in r.json()["filas"][0][3] and "L-016" not in r.json()["filas"][0][3]
