"""Capa de repositorio: único lugar donde se escribe SQL.

Todas las consultas usan bind variables (:nombre); no existe concatenación de
texto en el SQL. Cursores y conexiones se cierran siempre en `finally`.
"""

import logging
from decimal import Decimal
from typing import Callable, List, Optional

import oracledb

from conexion import obtener_conexion
from errores import ErrorBaseDatos
from modelos import Indicador, RegistroHistorial

logger = logging.getLogger(__name__)

ORA_UNIQUE_VIOLATION = 1


class RepositorioBase:
    """Ejecuta SQL parametrizado con manejo de errores, rollback y cierre de recursos."""

    def __init__(self, fabrica_conexion: Callable = obtener_conexion):
        self._fabrica_conexion = fabrica_conexion

    def _escribir(self, sql: str, parametros: dict) -> None:
        conexion = None
        cursor = None
        try:
            conexion = self._fabrica_conexion()
            cursor = conexion.cursor()
            cursor.execute(sql, parametros)
            conexion.commit()
        except oracledb.DatabaseError as exc:
            if conexion is not None:
                try:
                    conexion.rollback()
                except oracledb.Error:
                    logger.error("No fue posible hacer rollback tras un error de BD.")
            logger.error("Error de base de datos al escribir: %s", exc)
            if self._es_violacion_unica(exc):
                raise ErrorBaseDatos("El registro ya existe.") from exc
            raise ErrorBaseDatos(
                "No se pudo guardar la información en la base de datos."
            ) from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conexion is not None:
                conexion.close()

    def _leer(self, sql: str, parametros: dict) -> list:
        conexion = None
        cursor = None
        try:
            conexion = self._fabrica_conexion()
            cursor = conexion.cursor()
            cursor.execute(sql, parametros)
            return cursor.fetchall()
        except oracledb.DatabaseError as exc:
            logger.error("Error de base de datos al leer: %s", exc)
            raise ErrorBaseDatos("No se pudo consultar la base de datos.") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conexion is not None:
                conexion.close()

    @staticmethod
    def _es_violacion_unica(exc: Exception) -> bool:
        try:
            return getattr(exc.args[0], "code", None) == ORA_UNIQUE_VIOLATION
        except (IndexError, AttributeError):
            return False


class UsuarioRepositorio(RepositorioBase):
    """Acceso a la tabla usuarios (solo se guarda el hash bcrypt)."""

    def obtener_hash(self, nombre_usuario: str) -> Optional[str]:
        filas = self._leer(
            "SELECT password_hash FROM usuarios WHERE nombre_usuario = :usuario",
            {"usuario": nombre_usuario},
        )
        return filas[0][0] if filas else None

    def crear(self, nombre_usuario: str, password_hash: str) -> None:
        self._escribir(
            "INSERT INTO usuarios (nombre_usuario, password_hash) "
            "VALUES (:usuario, :pw_hash)",
            {"usuario": nombre_usuario, "pw_hash": password_hash},
        )


class IndicadorRepositorio(RepositorioBase):
    """Acceso a la tabla historial_indicadores."""

    _SQL_INSERT = (
        "INSERT INTO historial_indicadores "
        "(codigo_indicador, nombre_indicador, unidad_medida, valor, "
        "fecha_indicador, usuario_consulta) "
        "VALUES (:codigo, :nombre, :unidad, :valor, :fecha, :usuario)"
    )

    _SQL_SELECT_BASE = (
        "SELECT id_consulta, codigo_indicador, nombre_indicador, unidad_medida, "
        "valor, fecha_indicador, TO_CHAR(fecha_registro, 'YYYY-MM-DD HH24:MI:SS'), "
        "usuario_consulta FROM historial_indicadores "
    )
    _SQL_SELECT_TODOS = (
        _SQL_SELECT_BASE
        + "WHERE usuario_consulta = :usuario "
        + "ORDER BY id_consulta DESC FETCH FIRST :limite ROWS ONLY"
    )
    _SQL_SELECT_POR_CODIGO = (
        _SQL_SELECT_BASE
        + "WHERE usuario_consulta = :usuario AND codigo_indicador = :codigo "
        + "ORDER BY id_consulta DESC FETCH FIRST :limite ROWS ONLY"
    )

    def guardar(self, indicador: Indicador, usuario_consulta: str) -> None:
        self._escribir(
            self._SQL_INSERT,
            {
                "codigo": indicador.codigo,
                "nombre": indicador.nombre,
                "unidad": indicador.unidad_medida,
                "valor": indicador.valor,
                "fecha": indicador.fecha,
                "usuario": usuario_consulta,
            },
        )

    def listar(
        self, usuario_consulta: str, codigo: Optional[str] = None, limite: int = 10
    ) -> List[RegistroHistorial]:
        if codigo:
            filas = self._leer(
                self._SQL_SELECT_POR_CODIGO,
                {"usuario": usuario_consulta, "codigo": codigo, "limite": limite},
            )
        else:
            filas = self._leer(
                self._SQL_SELECT_TODOS, {"usuario": usuario_consulta, "limite": limite}
            )
        return [
            RegistroHistorial(
                id_consulta=int(f[0]),
                codigo=f[1],
                nombre=f[2],
                unidad_medida=f[3],
                valor=Decimal(str(f[4])),
                fecha_indicador=f[5],
                fecha_registro=f[6],
                usuario=f[7],
            )
            for f in filas
        ]
