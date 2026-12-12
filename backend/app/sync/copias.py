"""Equipo: copias de seguridad de la base local.

Una copia es la base SQLite completa, guardada en `copias/` junto a la base, con un
archivo `.json` que la describe. Viven fuera de la base, asi que sobreviven a que
se conecte el equipo a un servidor (que reemplaza los datos) o se restaure otra copia.
Nunca se envian al servidor.
"""
import json
import re
import shutil
import sqlite3
from contextlib import closing
from datetime import timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core import reloj
from app.core.database import Base
from app.core.migracion_autores import actualizar_esquema_materiales
from app.core.migracion_multa_monto import agregar_monto_pagado
from app.core.migracion_retiro import agregar_fecha_retiro_solicitada
from app.modelos.sincronizacion import SyncLote
from app.sync import estado_local

ANTES_DE_CONECTAR = "antes_de_conectar"
ANTES_DE_DESCONECTAR = "antes_de_desconectar"
ANTES_DE_RESTAURAR = "antes_de_restaurar"
PROGRAMADA = "programada"
MANUAL = "manual"
IMPORTADA = "importada"

# Las que crea el programa se limpian solas; las que pidio una persona, no.
AUTOMATICAS = (ANTES_DE_CONECTAR, ANTES_DE_DESCONECTAR, ANTES_DE_RESTAURAR, PROGRAMADA)
AUTOMATICAS_QUE_SE_CONSERVAN = 10

_ID_VALIDO = re.compile(r"^[0-9]{8}-[0-9]{6}-[0-9]{6}_[a-z_]+$")
_TABLAS_NECESARIAS = ("usuarios", "materiales", "prestamos_cabecera", "configuracion_local")


def ruta_de_la_base(db: Session) -> Path:
    return Path(db.get_bind().url.database)


def carpeta(db: Session) -> Path:
    destino = ruta_de_la_base(db).parent / "copias"
    destino.mkdir(parents=True, exist_ok=True)
    return destino


# -------------------------------------------------------------------- consulta
def listar(db: Session) -> List[Dict[str, Any]]:
    """Copias disponibles, de la mas nueva a la mas vieja."""
    copias = []
    for ficha in carpeta(db).glob("*.json"):
        try:
            datos = json.loads(ficha.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if ficha.with_suffix(".db").exists():
            copias.append(datos)
    return sorted(copias, key=lambda c: c["id"], reverse=True)


def copia_local_previa(db: Session) -> Optional[Dict[str, Any]]:
    """La ultima copia de los datos propios del equipo, hecha antes de conectarlo."""
    for copia in listar(db):
        if copia["motivo"] == ANTES_DE_CONECTAR and not copia["conectado"]:
            return copia
    return None


def _archivo(db: Session, copia_id: str) -> Path:
    # El identificador forma parte de una ruta: solo se acepta con su forma exacta.
    archivo = carpeta(db) / f"{copia_id}.db"
    if not _ID_VALIDO.match(copia_id) or not archivo.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Esa copia no existe")
    return archivo


# -------------------------------------------------------------------- creacion
def crear(db: Session, motivo: str, conservar: Iterable[str] = ()) -> Dict[str, Any]:
    """Guarda una copia consistente de la base (se puede hacer con el programa en uso)."""
    db.commit()
    copia_id = _nuevo_id(motivo)
    destino = carpeta(db) / f"{copia_id}.db"
    parcial = destino.with_suffix(".parcial")
    try:
        _copiar_base(ruta_de_la_base(db), parcial)
        parcial.replace(destino)
        ficha = _escribir_ficha(destino, copia_id, motivo)
    except (OSError, sqlite3.Error) as error:
        parcial.unlink(missing_ok=True)
        destino.unlink(missing_ok=True)
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, f"No se pudo guardar la copia: {error}"
        )
    _depurar(db, conservar=[copia_id, *conservar])
    return ficha


def crear_programada_si_toca(db: Session, cada_horas: int) -> Optional[Dict[str, Any]]:
    """Crea la copia periodica si ya pasaron `cada_horas` desde la anterior (0 = nunca)."""
    if cada_horas <= 0:
        return None
    ultima = next((c for c in listar(db) if c["motivo"] == PROGRAMADA), None)
    if ultima is not None:
        limite = (reloj.ahora_utc() - timedelta(hours=cada_horas)).strftime("%Y%m%d-%H%M%S-%f")
        if ultima["id"].split("_")[0] > limite:
            return None
    return crear(db, PROGRAMADA)


def eliminar(db: Session, copia_id: str) -> None:
    archivo = _archivo(db, copia_id)
    archivo.unlink()
    archivo.with_suffix(".json").unlink(missing_ok=True)


def exportar(db: Session, copia_id: str, destino: str) -> Path:
    """Escribe la copia donde la persona elija (otra carpeta, una memoria USB...)."""
    ruta = Path(destino)
    if not ruta.is_absolute() or ruta.suffix.lower() != ".db":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Elige un archivo terminado en .db")
    if ruta.resolve() == ruta_de_la_base(db).resolve():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No se puede sobrescribir la base en uso")
    try:
        shutil.copyfile(_archivo(db, copia_id), ruta)
    except OSError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"No se pudo escribir el archivo: {error}")
    return ruta


def importar(db: Session, origen: str) -> Dict[str, Any]:
    """Agrega a la lista una copia guardada fuera del programa."""
    ruta = Path(origen)
    if not ruta.is_file():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No se encontro ese archivo")
    _validar(ruta)
    copia_id = _nuevo_id(IMPORTADA)
    destino = carpeta(db) / f"{copia_id}.db"
    shutil.copyfile(ruta, destino)
    return _escribir_ficha(destino, copia_id, IMPORTADA)


# ---------------------------------------------------------------- restauracion
def restaurar(db: Session, copia_id: str, mantener_servidor: bool = False) -> None:
    """Reemplaza la base en uso por la copia.

    El equipo queda trabajando en local: una copia vieja no debe enviar datos
    antiguos a un servidor. `mantener_servidor` solo sirve para deshacer una
    conexion que fallo a la mitad.
    """
    archivo = _archivo(db, copia_id)
    _validar(archivo)
    destino = ruta_de_la_base(db)
    motor_bd = db.get_bind()
    db.close()  # suelta la base antes de reemplazar su contenido
    try:
        _copiar_base(archivo, destino)
    except sqlite3.Error as error:
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, f"No se pudo restaurar la copia: {error}"
        )

    # La copia puede ser de una version anterior del programa.
    Base.metadata.create_all(bind=motor_bd)
    with motor_bd.begin() as conexion:
        actualizar_esquema_materiales(conexion)
        agregar_fecha_retiro_solicitada(conexion)
        agregar_monto_pagado(conexion)

    if not mantener_servidor:
        estado_local.escribir(db, estado_local.CLAVE_SERVIDOR_URL, None)
        estado_local.escribir(db, estado_local.CLAVE_ULTIMO_ERROR, None)
        db.execute(delete(SyncLote))
        db.commit()
        estado_local.borrar_cursores(db)


# ------------------------------------------------------------------- internas
def _nuevo_id(motivo: str) -> str:
    return f"{reloj.ahora_utc().strftime('%Y%m%d-%H%M%S-%f')}_{motivo}"


def _copiar_base(origen: Path, destino: Path) -> None:
    with closing(sqlite3.connect(origen, timeout=30)) as fuente:
        with closing(sqlite3.connect(destino, timeout=30)) as salida:
            fuente.backup(salida)


def _validar(archivo: Path) -> None:
    """Comprueba que el archivo sea una base de BiblioGest sana y con usuarios."""
    invalida = HTTPException(
        status.HTTP_400_BAD_REQUEST, "Ese archivo no es una copia de BiblioGest o esta dañado"
    )
    try:
        with closing(sqlite3.connect(archivo)) as base:
            if base.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise invalida
            tablas = {f[0] for f in base.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not tablas.issuperset(_TABLAS_NECESARIAS):
                raise invalida
            if base.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
                raise invalida
    except sqlite3.Error:
        raise invalida


def _escribir_ficha(archivo: Path, copia_id: str, motivo: str) -> Dict[str, Any]:
    with closing(sqlite3.connect(archivo)) as base:
        def contar(tabla: str) -> int:
            return base.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]

        conectado = base.execute(
            "SELECT COUNT(*) FROM configuracion_local WHERE clave = ?",
            (estado_local.CLAVE_SERVIDOR_URL,),
        ).fetchone()[0] > 0
        ficha = {
            "id": copia_id,
            "creada_en": reloj.ahora_utc().isoformat(),
            "motivo": motivo,
            "conectado": conectado,  # los datos eran los de un servidor
            "usuarios": contar("usuarios"),
            "materiales": contar("materiales"),
            "prestamos": contar("prestamos_cabecera"),
        }
    archivo.with_suffix(".json").write_text(json.dumps(ficha), encoding="utf-8")
    return ficha


def _depurar(db: Session, conservar: Iterable[str]) -> None:
    """Borra las automaticas mas viejas, sin tocar los datos locales de antes de conectar."""
    protegidas = set(conservar)
    previa = copia_local_previa(db)
    if previa is not None:
        protegidas.add(previa["id"])
    automaticas = [c for c in listar(db) if c["motivo"] in AUTOMATICAS]
    for copia in automaticas[AUTOMATICAS_QUE_SE_CONSERVAN:]:
        if copia["id"] not in protegidas:
            eliminar(db, copia["id"])
