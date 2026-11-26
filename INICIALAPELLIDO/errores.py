"""Excepciones propias de la aplicación.

Cada excepción lleva un `mensaje` pensado para mostrarse al usuario:
nunca contiene trazas técnicas, rutas internas ni credenciales.
El detalle técnico se registra únicamente en el archivo de log.
"""


class ErrorAplicacion(Exception):
    """Clase base de los errores controlados del sistema."""

    def __init__(self, mensaje: str):
        super().__init__(mensaje)
        self.mensaje = mensaje


class ErrorValidacion(ErrorAplicacion):
    """La entrada del usuario no cumple las reglas de validación."""


class ErrorAutenticacion(ErrorAplicacion):
    """Usuario o contraseña incorrectos."""


class ErrorConfiguracion(ErrorAplicacion):
    """Falta configuración (por ejemplo, variables de entorno)."""


class ErrorServicioExterno(ErrorAplicacion):
    """Falla al consumir la API externa (red, HTTP o formato de datos)."""


class ErrorBaseDatos(ErrorAplicacion):
    """Falla en la capa de persistencia (OracleDB)."""
