import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, String, Text
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base
from app.modelos.sincronizable import Sincronizable


class AjusteSistema(Sincronizable, Base):
    """Ajuste que un administrador cambia desde Configuracion y vale para todos.

    Se guarda en la base (y se sincroniza con los equipos) en lugar de en variables
    de entorno, para poder cambiarlo sin reiniciar el servidor.
    """

    __tablename__ = "ajustes_sistema"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    clave = Column(String(60), unique=True, nullable=False)
    valor = Column(Text, nullable=False)

    eliminado = Column(Boolean, default=False, nullable=False)
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, index=True)

    def __repr__(self):
        return f"<AjusteSistema {self.clave}={self.valor}>"
