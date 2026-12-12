"""Los PDF y Excel exportados llevan los escudos de la FCEA y de la UNC."""
from io import BytesIO

from openpyxl import load_workbook

from app.servicios.exportacion.excel_exportador import a_excel
from app.servicios.exportacion.logos import logo_fcea, logo_unc
from app.servicios.exportacion.pdf_exportador import a_pdf
from app.servicios.exportacion.tabla_exportable import TablaExportable

TABLA = TablaExportable("Reporte de prueba", ["Persona", "Estado"], [["Ana", "Activo"]], "Sin filtros")


def test_los_escudos_estan_empaquetados():
    assert logo_fcea() is not None and logo_unc() is not None


def test_el_excel_trae_los_dos_escudos_y_la_tabla_sigue_ordenada():
    libro = load_workbook(BytesIO(a_excel(TABLA)))
    hoja = libro.active

    assert len(hoja._images) == 2
    assert hoja["A1"].value == "Reporte de prueba"
    encabezado = next(f for f in hoja.iter_rows(values_only=True) if f[0] == "Persona")
    assert encabezado[:2] == ("Persona", "Estado")
    assert hoja.freeze_panes == "A5"  # debajo del encabezado (fila 4)


def test_el_pdf_con_escudos_se_genera():
    pdf = a_pdf(TABLA)

    assert pdf.startswith(b"%PDF")
    assert pdf.count(b"/Subtype /Image") >= 2
