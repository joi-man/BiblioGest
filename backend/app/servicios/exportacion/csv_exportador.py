"""Convierte una TablaExportable en un archivo CSV."""
import csv
from io import StringIO

from app.servicios.exportacion.tabla_exportable import TablaExportable

# Excel en espanol separa las columnas con punto y coma; con coma abre todo en una sola columna.
SEPARADOR = ";"


def _sin_formula(valor):
    """Antepone un apostrofo a lo que Excel tomaria por formula (no a numeros como +595...)."""
    if isinstance(valor, str) and valor[:1] in ("=", "@", "+", "-"):
        if valor[0] in ("=", "@") or not valor[1:2].isdigit():
            return "'" + valor
    return valor


def a_csv(tabla: TablaExportable) -> bytes:
    """Genera el CSV: una fila de encabezados y luego los datos, sin titulo ni filtros.

    Va en UTF-8 con BOM para que Excel respete tildes y la letra n con tilde.
    """
    salida = StringIO(newline="")
    escritor = csv.writer(salida, delimiter=SEPARADOR, lineterminator="\r\n")
    escritor.writerow(tabla.columnas)
    escritor.writerows([_sin_formula(valor) for valor in fila] for fila in tabla.filas)
    return salida.getvalue().encode("utf-8-sig")
