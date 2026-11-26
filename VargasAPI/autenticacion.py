"""Módulo de autenticación basado en bcrypt."""

import logging

from errores import ErrorAutenticacion
from repositorio import UsuarioRepositorio
from seguridad import (
    hashear_contrasena,
    validar_contrasena_login,
    validar_usuario,
    verificar_contrasena,
)

logger = logging.getLogger(__name__)

MENSAJE_CREDENCIALES = "Usuario o contraseña incorrectos."

# Hash señuelo: se verifica aun cuando el usuario no existe para que el tiempo de
# respuesta no revele si la cuenta existe (evita enumeración de usuarios).
_HASH_SENUELO = hashear_contrasena("contrasena-senuelo-no-valida")


class Autenticador:
    def __init__(self, repositorio_usuarios: UsuarioRepositorio):
        self._repositorio = repositorio_usuarios

    def autenticar(self, usuario: str, contrasena: str) -> str:
        """Devuelve el nombre de usuario validado o lanza ErrorAutenticacion."""
        usuario = validar_usuario(usuario)
        contrasena = validar_contrasena_login(contrasena)

        hash_guardado = self._repositorio.obtener_hash(usuario)
        if hash_guardado is None:
            verificar_contrasena(contrasena, _HASH_SENUELO)
            logger.warning("Intento de login con usuario inexistente.")
            raise ErrorAutenticacion(MENSAJE_CREDENCIALES)

        if not verificar_contrasena(contrasena, hash_guardado):
            logger.warning("Contraseña incorrecta para el usuario '%s'.", usuario)
            raise ErrorAutenticacion(MENSAJE_CREDENCIALES)

        logger.info("Inicio de sesión correcto: '%s'.", usuario)
        return usuario
