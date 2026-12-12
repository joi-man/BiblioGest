"""Escudos de la facultad y la universidad que encabezan los PDF y Excel exportados."""
from pathlib import Path
from typing import Optional

# Carpeta `app/recursos`. El instalador de escritorio la empaqueta con el mismo nombre.
_CARPETA = Path(__file__).resolve().parent.parent.parent / "recursos"


def _ruta(nombre: str) -> Optional[Path]:
    ruta = _CARPETA / nombre
    return ruta if ruta.is_file() else None


def logo_fcea() -> Optional[Path]:
    """Facultad de Ciencias Economicas y Administrativas (UNC). None si falta el archivo."""
    return _ruta("fcea.png")


def logo_unc() -> Optional[Path]:
    """Universidad Nacional de Concepcion. None si falta el archivo."""
    return _ruta("unc.png")
