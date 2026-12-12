from sqlalchemy import Column, Float, Integer, String

from app.core.database import Base


class IntentoAcceso(Base):
    """Fallos seguidos de una clave (inicio de sesion o codigo de recuperacion).

    No se sincroniza: cada servidor lleva su propio conteo.
    """

    __tablename__ = "intentos_acceso"

    clave = Column(String(300), primary_key=True)
    fallos = Column(Integer, nullable=False, default=0)
    # Instante (segundos desde 1970) hasta el que la clave esta bloqueada.
    bloqueado_hasta = Column(Float, nullable=True)
