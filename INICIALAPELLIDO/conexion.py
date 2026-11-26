"""Capa de conexión a OracleDB.

Las credenciales NUNCA se escriben en el código: se leen desde variables de
entorno (ORACLE_USER, ORACLE_PASSWORD, ORACLE_DSN) con os.environ.get().
"""

import os

import oracledb

from errores import ErrorConfiguracion


def cargar_dotenv_si_existe() -> None:
    """Carga un archivo .env local (solo desarrollo) si python-dotenv está instalado."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def _resolver_modo_conexion(usuario: str, rol: str | None) -> int:
    """Determina el modo de autenticación de OracleDB (por ejemplo, SYSDBA)."""
    rol_limpio = (rol or "").strip().upper()
    if rol_limpio == "SYSDBA" or usuario.strip().upper() == "SYS":
        return oracledb.AUTH_MODE_SYSDBA
    return oracledb.AUTH_MODE_DEFAULT


def cargar_configuracion() -> dict:
    """Lee la configuración de OracleDB desde variables de entorno."""
    cargar_dotenv_si_existe()

    usuario = os.environ.get("ORACLE_USER")
    password = os.environ.get("ORACLE_PASSWORD")
    dsn = os.environ.get("ORACLE_DSN")
    rol = os.environ.get("ORACLE_ROLE")

    faltantes = [
        nombre
        for nombre, valor in (
            ("ORACLE_USER", usuario),
            ("ORACLE_PASSWORD", password),
            ("ORACLE_DSN", dsn),
        )
        if not valor
    ]
    if faltantes:
        raise ErrorConfiguracion(
            "Falta configurar las variables de entorno: " + ", ".join(faltantes) + "."
        )

    return {
        "user": usuario,
        "password": password,
        "dsn": dsn,
        "mode": _resolver_modo_conexion(usuario, rol),
    }


def obtener_conexion() -> "oracledb.Connection":
    """Abre una conexión nueva. Quien la use es responsable de cerrarla."""
    config = cargar_configuracion()
    return oracledb.connect(
        user=config["user"],
        password=config["password"],
        dsn=config["dsn"],
        mode=config["mode"],
    )