"""Convierte una TablaExportable en un libro de Excel (.xlsx)."""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.drawing.image import Image as ImagenExcel
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, OneCellAnchor
from openpyxl.drawing.xdr import XDRPositiveSize2D
from openpyxl.utils.units import pixels_to_EMU
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.servicios.exportacion.logos import logo_fcea, logo_unc
from app.servicios.exportacion.tabla_exportable import TablaExportable

_COLOR_ENCABEZADO = "3B2F2A"
_ANCHO_MINIMO = 10
_ANCHO_MAXIMO = 50


def _limpio(valor):
    """Quita los caracteres que un .xlsx no admite."""
    return ILLEGAL_CHARACTERS_RE.sub("", valor) if isinstance(valor, str) else valor


def a_excel(tabla: TablaExportable) -> bytes:
    """Genera el archivo .xlsx con encabezado destacado y columnas autoajustadas."""
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Listado"

    hoja.append([tabla.titulo])
    hoja["A1"].font = Font(bold=True, size=14)
    # La primera fila es alta: a la izquierda van los escudos de la facultad y la
    # universidad y el titulo se corre a su derecha. Asi la tabla no cambia de lugar.
    hoja.row_dimensions[1].height = _ALTO_ESCUDOS_PX * 0.75
    hoja["A1"].alignment = Alignment(vertical="center", indent=_SANGRIA_TITULO)
    _poner_escudos(hoja)
    hoja.append([_limpio(tabla.descripcion)])
    hoja.append([])  # fila en blanco antes de la tabla

    hoja.append(tabla.columnas)
    # Se lee despues de agregarla: la fila en blanco anterior no cuenta para max_row.
    fila_encabezado = hoja.max_row
    for celda in hoja[fila_encabezado]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor=_COLOR_ENCABEZADO)
        celda.alignment = Alignment(vertical="center")

    numero = fila_encabezado  # cada fila de datos va a continuacion del encabezado
    for fila in tabla.filas:
        fila = [_limpio(valor) for valor in fila]
        hoja.append(fila)
        numero += 1
        _forzar_texto(hoja, numero, fila)

    _ajustar_anchos(hoja, tabla, fila_encabezado)
    hoja.freeze_panes = hoja.cell(row=fila_encabezado + 1, column=1)

    salida = BytesIO()
    libro.save(salida)
    return salida.getvalue()


_ALTO_ESCUDOS_PX = 64
_SANGRIA_TITULO = 20  # en anchos de caracter: deja libres los dos escudos


def _poner_escudos(hoja) -> None:
    """Los dos escudos (universidad y facultad), uno junto al otro, en la esquina superior izquierda."""
    desplazamiento = 4
    for ruta in (logo_unc(), logo_fcea()):
        if ruta is None:
            continue
        imagen = ImagenExcel(str(ruta))
        proporcion = imagen.width / imagen.height
        ancho = int(_ALTO_ESCUDOS_PX * proporcion)
        marca = AnchorMarker(col=0, row=0, colOff=pixels_to_EMU(desplazamiento), rowOff=pixels_to_EMU(2))
        tamano = XDRPositiveSize2D(pixels_to_EMU(ancho), pixels_to_EMU(_ALTO_ESCUDOS_PX - 4))
        imagen.anchor = OneCellAnchor(_from=marca, ext=tamano)
        hoja.add_image(imagen)
        desplazamiento += ancho + 8


_INICIO_DE_FORMULA = ("=", "+", "-", "@")


def _forzar_texto(hoja, numero: int, fila) -> None:
    """Marca como texto las celdas que parecerian una formula.

    Evita que un valor escrito por un usuario que empiece con "=" se ejecute
    como formula al abrir el archivo. Solo se revisan esas celdas: recorrer la
    hoja entera en cada fila haria el archivo lentisimo con miles de filas.
    """
    for columna, valor in enumerate(fila, start=1):
        if isinstance(valor, str) and valor.startswith(_INICIO_DE_FORMULA):
            hoja.cell(row=numero, column=columna).data_type = "s"


def _ajustar_anchos(hoja, tabla: TablaExportable, fila_encabezado: int) -> None:
    """Ancho de cada columna segun su texto mas largo, con minimo y maximo."""
    for indice, columna in enumerate(tabla.columnas, start=1):
        mas_largo = max(
            [len(columna)] + [len(str(fila[indice - 1])) for fila in tabla.filas]
        )
        ancho = min(max(mas_largo + 2, _ANCHO_MINIMO), _ANCHO_MAXIMO)
        hoja.column_dimensions[get_column_letter(indice)].width = ancho
