"""Capa de dominio: entidades del negocio, sin lógica de red ni de base de datos."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Indicador:
    """Indicador económico obtenido desde mindicador.cl."""

    codigo: str
    nombre: str
    unidad_medida: str
    valor: Decimal
    fecha: str


@dataclass(frozen=True)
class RegistroHistorial:
    """Fila almacenada en la tabla historial_indicadores."""

    id_consulta: int
    codigo: str
    nombre: str
    unidad_medida: str
    valor: Decimal
    fecha_indicador: str
    fecha_registro: str
    usuario: str
