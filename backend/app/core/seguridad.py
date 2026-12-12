from datetime import datetime, timedelta
from typing import Optional
import jwt
from passlib.context import CryptContext
from .config import configuracion


# Contexto para hashear contrasenas. Con 10 rondas (el minimo que recomienda OWASP)
# verificar una clave tarda unos 100 ms en un equipo normal; con 12 eran 4 veces mas y
# en el servidor gratuito el inicio de sesion demoraba varios segundos.
RONDAS_BCRYPT = 10
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__default_rounds=RONDAS_BCRYPT,
    bcrypt__min_rounds=RONDAS_BCRYPT,
    bcrypt__max_rounds=RONDAS_BCRYPT,
)


def necesita_nuevo_hash(contrasena_hasheada: str) -> bool:
    """Indica si el hash se hizo con otro costo y conviene recalcularlo al ingresar."""
    try:
        return pwd_context.needs_update(contrasena_hasheada)
    except ValueError:
        return False


def hashear_contrasena(contrasena: str) -> str:
    """Hashear una contrasena."""
    return pwd_context.hash(contrasena)


def verificar_contrasena(contrasena_plana: str, contrasena_hasheada: str) -> bool:
    """Verificar una contrasena contra su hash.

    Un hash que no es valido (por ejemplo el marcador "!" de quienes no usan el
    ejecutable) nunca coincide.
    """
    try:
        return pwd_context.verify(contrasena_plana, contrasena_hasheada)
    except ValueError:
        return False


def crear_token_acceso(datos: dict, tiempo_expiracion: Optional[timedelta] = None) -> str:
    """Crear un token JWT de acceso."""
    a_copiar = datos.copy()
    if tiempo_expiracion:
        expiracion = datetime.utcnow() + tiempo_expiracion
    else:
        expiracion = datetime.utcnow() + timedelta(minutes=configuracion.EXPIRACION_TOKEN_MINUTOS)
    
    a_copiar.update({"exp": expiracion})
    token_jwt = jwt.encode(a_copiar, configuracion.SECRETO_JWT, algorithm=configuracion.ALGORITMO_JWT)
    return token_jwt


def decodificar_token_acceso(token: str) -> Optional[dict]:
    """Decodificar y validar un token JWT."""
    try:
        payload = jwt.decode(token, configuracion.SECRETO_JWT, algorithms=[configuracion.ALGORITMO_JWT])
        return payload
    except jwt.PyJWTError:
        return None
