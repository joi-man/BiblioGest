"""Esquemas de la API propia del ejecutable de escritorio."""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.politica_contrasena import validar_contrasena


class ConfigurarSoloLocal(BaseModel):
    """Datos del primer administrador de un equipo sin servidor."""

    username: str = Field(..., min_length=3, max_length=50)
    correo_electronico: EmailStr
    numero_documento: str = Field(..., min_length=3, max_length=20)
    nombre: str = Field(..., min_length=1, max_length=100)
    apellido: str = Field(..., min_length=1, max_length=100)
    contrasena: str

    _politica = field_validator("contrasena")(validar_contrasena)


class ConectarServidor(BaseModel):
    servidor_url: str = Field(..., min_length=1, max_length=255)
    usuario: str = Field(..., min_length=1, max_length=255)
    contrasena: str = Field(..., min_length=1, max_length=128)
    reemplazar_datos_locales: bool = False


class EstadoLocal(BaseModel):
    modo: str
    configurado: bool  # ya hay al menos un usuario
    servidor_url: Optional[str]
    conectado: Optional[bool]  # None = todavia no se sabe
    sincronizando: bool
    pendientes: int  # lotes por enviar
    conflictos: int  # lotes rechazados por revisar
    ultima_sincronizacion: Optional[str]
    ultimo_error: Optional[str]
    requiere_inicio_de_sesion: bool  # hay servidor pero nadie ha iniciado sesion aun
    # El servidor dejo de aceptar a quien tiene la sesion abierta (eliminado, suspendido o con
    # otra contrasena): la pantalla debe cerrarla. None si no hay nada que avisar.
    sesion_rechazada: Optional[str] = None


class ResumenSincronizacionRespuesta(BaseModel):
    enviados: int
    conflictos: int
    recibidos: int
    estado: EstadoLocal


class ConflictoRespuesta(BaseModel):
    id: UUID
    creado_en: datetime
    descripcion: str
    mensaje: Optional[str]


class Desconectar(BaseModel):
    # False: seguir con los datos bajados del servidor. True: volver a los de antes de conectar.
    volver_a_locales: bool = False


class CopiaRespuesta(BaseModel):
    id: str
    creada_en: str
    motivo: str
    conectado: bool
    usuarios: int
    materiales: int
    prestamos: int


class CopiasRespuesta(BaseModel):
    copias: List[CopiaRespuesta]
    copia_local_previa: Optional[str]  # id de los datos propios de antes de conectar


class ExportarCopia(BaseModel):
    destino: str = Field(min_length=1)


class ImportarCopia(BaseModel):
    ruta: str = Field(min_length=1)


class AjustesLocales(BaseModel):
    copia_cada_horas: int = Field(ge=0, le=720)  # 0 = sin copias periodicas
