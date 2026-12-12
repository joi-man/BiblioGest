from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.politica_contrasena import validar_contrasena


class LoginRequest(BaseModel):
    correo_o_usuario: str = Field(..., min_length=1, max_length=255)
    contrasena: str = Field(..., min_length=1, max_length=128)


class OlvidoContrasenaRequest(BaseModel):
    correo: EmailStr


class CodigoExternoRequest(BaseModel):
    """Codigo que un equipo con el ejecutable pide enviar por correo desde el servidor."""

    correo: EmailStr
    codigo: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")


class RestablecerContrasenaRequest(BaseModel):
    correo: EmailStr
    codigo: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")
    nueva_contrasena: str

    _politica = field_validator("nueva_contrasena")(validar_contrasena)


class CambiarContrasenaRequest(BaseModel):
    """Cambio de contrasena de quien tiene la sesion iniciada."""

    contrasena_actual: str = Field(..., min_length=1, max_length=128)
    nueva_contrasena: str

    _politica = field_validator("nueva_contrasena")(validar_contrasena)


class MensajeRespuesta(BaseModel):
    mensaje: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: "UsuarioRespuesta"


class UsuarioRespuesta(BaseModel):
    id: str
    username: str
    correo_electronico: str
    numero_documento: str
    nombre: str
    apellido: str
    rol: str
    telefono: str | None = None
    activo: bool

    class Config:
        from_attributes = True


# Resolver referencia circular
LoginResponse.model_rebuild()
