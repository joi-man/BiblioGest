"""Politica de contrasenas: las reglas que debe cumplir toda contrasena nueva.

Se aplica al crear usuarios, cambiar o restablecer la contrasena y al configurar
el primer administrador de un equipo. El inicio de sesion NO la exige: las
contrasenas anteriores a la politica siguen sirviendo hasta que se cambien.
La aplicacion muestra las mismas reglas mientras la persona escribe
(`frontend/lib/features/core/politica_contrasena.dart`); mantenerlas iguales.
"""
import re
from typing import List

LONGITUD_MINIMA = 8
LONGITUD_MAXIMA = 72  # limite de bcrypt


def incumplimientos(contrasena: str) -> List[str]:
    """Reglas que la contrasena no cumple, en palabras. Lista vacia si es valida."""
    faltan = []
    if len(contrasena) < LONGITUD_MINIMA:
        faltan.append(f"al menos {LONGITUD_MINIMA} caracteres")
    if len(contrasena) > LONGITUD_MAXIMA:
        faltan.append(f"no mas de {LONGITUD_MAXIMA} caracteres")
    if not re.search(r"[a-z]", contrasena):
        faltan.append("una letra minuscula")
    if not re.search(r"[A-Z]", contrasena):
        faltan.append("una letra mayuscula")
    if not re.search(r"\d", contrasena):
        faltan.append("un numero")
    if not re.search(r"[^A-Za-z0-9\s]", contrasena):
        faltan.append("un simbolo (por ejemplo - # ! @ $ %)")
    if contrasena != contrasena.strip():
        faltan.append("sin espacios al inicio ni al final")
    return faltan


def validar_contrasena(contrasena: str) -> str:
    """Validador de esquemas: devuelve la contrasena o falla explicando que le falta."""
    faltan = incumplimientos(contrasena)
    if faltan:
        raise ValueError("La contraseña debe tener " + ", ".join(faltan))
    return contrasena
