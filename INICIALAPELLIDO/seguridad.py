"""Mecanismos de seguridad: validación de entradas y hashing con bcrypt."""

import re

import bcrypt

from errores import ErrorValidacion

# Lista blanca estricta de indicadores aceptados por el sistema.
INDICADORES_PERMITIDOS = ("dolar", "euro", "uf", "utm", "ipc")

# bcrypt solo procesa hasta 72 bytes de la contraseña.
MAX_BYTES_CONTRASENA = 72
MIN_LARGO_CONTRASENA_NUEVA = 8

_RE_USUARIO = re.compile(r"[A-Za-z0-9_.-]{3,50}")


def validar_usuario(nombre: str) -> str:
    """Valida el nombre de usuario (no vacío, 3-50 caracteres seguros)."""
    if nombre is None or not nombre.strip():
        raise ErrorValidacion("El usuario no puede estar vacío.")
    nombre = nombre.strip()
    if not _RE_USUARIO.fullmatch(nombre):
        raise ErrorValidacion(
            "El usuario debe tener entre 3 y 50 caracteres: letras, números, '.', '_' o '-'."
        )
    return nombre


def validar_contrasena_login(contrasena: str) -> str:
    """Al iniciar sesión solo se exige que la contraseña no esté vacía."""
    if contrasena is None or not contrasena.strip():
        raise ErrorValidacion("La contraseña no puede estar vacía.")
    return contrasena


def validar_contrasena_nueva(contrasena: str) -> str:
    """Política mínima para contraseñas nuevas (registro de usuarios)."""
    validar_contrasena_login(contrasena)
    if len(contrasena) < MIN_LARGO_CONTRASENA_NUEVA:
        raise ErrorValidacion(
            f"La contraseña debe tener al menos {MIN_LARGO_CONTRASENA_NUEVA} caracteres."
        )
    if len(contrasena.encode("utf-8")) > MAX_BYTES_CONTRASENA:
        raise ErrorValidacion("La contraseña es demasiado larga (máximo 72 bytes).")
    if not (re.search(r"[A-Za-z]", contrasena) and re.search(r"\d", contrasena)):
        raise ErrorValidacion("La contraseña debe combinar letras y números.")
    return contrasena


def validar_indicador(texto: str) -> str:
    """Normaliza y verifica que el indicador pertenezca a la lista permitida."""
    if texto is None or not texto.strip():
        raise ErrorValidacion("Debe indicar un indicador.")
    codigo = texto.strip().lower()
    if codigo not in INDICADORES_PERMITIDOS:
        raise ErrorValidacion(
            "Indicador no permitido. Opciones válidas: " + ", ".join(INDICADORES_PERMITIDOS) + "."
        )
    return codigo


def hashear_contrasena(contrasena: str) -> str:
    """Devuelve el hash bcrypt (con sal aleatoria) listo para almacenar."""
    hash_bytes = bcrypt.hashpw(contrasena.encode("utf-8"), bcrypt.gensalt())
    return hash_bytes.decode("utf-8")


def verificar_contrasena(contrasena: str, hash_almacenado: str) -> bool:
    """Compara la contraseña con el hash almacenado usando bcrypt.checkpw."""
    try:
        return bcrypt.checkpw(contrasena.encode("utf-8"), hash_almacenado.encode("utf-8"))
    except ValueError:
        # Hash malformado o contraseña fuera de rango: se trata como credencial inválida.
        return False
