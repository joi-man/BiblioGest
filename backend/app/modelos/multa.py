import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.modelos.sincronizable import Sincronizable


class Multa(Sincronizable, Base):
    """Sancion a un usuario. El sistema solo la registra y bloquea nuevos prestamos.

    Como se resuelve (reponer el material, pagar su costo, entregar uno nuevo,
    impedir otras gestiones de la institucion...) lo decide la institucion fuera
    del sistema; aqui queda anotado que se cumplio.
    """

    __tablename__ = "multas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id = Column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=False, index=True)
    # Item que la origino, si viene de una devolucion o de un prestamo.
    prestamo_detalle_id = Column(UUID(as_uuid=True), ForeignKey("prestamos_detalle.id"), nullable=True)

    # reposicion: no puede pedir hasta que se cumpla. suspension: no puede pedir hasta `bloqueado_hasta`.
    tipo = Column(String(20), nullable=False)
    motivo = Column(String(20), nullable=False)  # retraso, dano_menor, dano_mayor, perdido, otro
    descripcion = Column(Text, nullable=True)
    bloqueado_hasta = Column(DateTime, nullable=True)

    estado = Column(String(20), nullable=False, default="pendiente")  # pendiente, cumplida, anulada
    resolucion = Column(String(30), nullable=True)  # como se cumplio
    # Solo si se cumplio pagando el costo: cuanto se pago (en guaranies).
    monto_pagado = Column(Numeric(12, 2), nullable=True)
    observaciones_resolucion = Column(Text, nullable=True)
    fecha_resolucion = Column(DateTime, nullable=True)

    creada_por_id = Column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True)
    resuelta_por_id = Column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True)

    eliminado = Column(Boolean, default=False, nullable=False)
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, index=True)

    usuario = relationship("Usuario", foreign_keys=[usuario_id])
    creada_por = relationship("Usuario", foreign_keys=[creada_por_id])
    resuelta_por = relationship("Usuario", foreign_keys=[resuelta_por_id])

    def __repr__(self):
        return f"<Multa {self.id} {self.tipo} {self.estado}>"
