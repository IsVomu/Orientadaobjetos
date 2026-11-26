"""Cliente HTTP para APIs públicas de indicadores económicos (librería oficial `requests`).

Fuentes, en orden de prioridad (si una falla, se prueba la siguiente):
  1. findic.cl      -> https://findic.cl/api/{indicador}
  2. mindicador.cl  -> https://mindicador.cl/api/{indicador}
"""

import logging
from decimal import Decimal, InvalidOperation

import requests

from errores import ErrorServicioExterno
from modelos import Indicador
from seguridad import validar_indicador

logger = logging.getLogger(__name__)

# Nombre y unidad por defecto, por si la API no los incluye en su respuesta.
CATALOGO_INDICADORES = {
    "dolar": ("Dólar observado", "Pesos"),
    "euro": ("Euro", "Pesos"),
    "uf": ("Unidad de fomento (UF)", "Pesos"),
    "utm": ("Unidad Tributaria Mensual (UTM)", "Pesos"),
    "ipc": ("Índice de Precios al Consumidor (IPC)", "Porcentaje"),
}


class ClienteIndicadores:
    """Consume las APIs con timeout, validación de respuesta y manejo de errores."""

    FUENTES = (
        ("findic.cl", "https://findic.cl/api"),
        ("mindicador.cl", "https://mindicador.cl/api"),
    )
    TIMEOUT_SEGUNDOS = 10

    def __init__(self, timeout: int = TIMEOUT_SEGUNDOS, fuentes=None):
        self._timeout = timeout
        self._fuentes = tuple(fuentes) if fuentes else self.FUENTES

    def obtener_indicador(self, codigo: str) -> Indicador:
        # Defensa en profundidad: se valida otra vez antes de armar la URL.
        codigo = validar_indicador(codigo)

        ultimo_error = None
        for nombre_fuente, url_base in self._fuentes:
            try:
                indicador = self._consultar_fuente(nombre_fuente, url_base, codigo)
                logger.info("Indicador '%s' obtenido desde %s.", codigo, nombre_fuente)
                return indicador
            except ErrorServicioExterno as exc:
                ultimo_error = exc
                logger.warning("La fuente %s falló para '%s'; se prueba la siguiente.", nombre_fuente, codigo)

        raise ErrorServicioExterno(
            "No fue posible obtener el indicador desde los servicios disponibles. "
            + ultimo_error.mensaje
        ) from ultimo_error

    def _consultar_fuente(self, nombre_fuente: str, url_base: str, codigo: str) -> Indicador:
        url = f"{url_base}/{codigo}"
        try:
            respuesta = requests.get(url, timeout=self._timeout, headers={"Accept": "application/json"})
            respuesta.raise_for_status()
            datos = respuesta.json()
            return self._extraer_indicador(datos, codigo)
        except requests.Timeout as exc:
            logger.warning("Timeout en %s ('%s'): %s", nombre_fuente, codigo, exc)
            raise ErrorServicioExterno(
                f"{nombre_fuente} tardó demasiado en responder."
            ) from exc
        except requests.exceptions.SSLError as exc:
            logger.warning("Error SSL en %s ('%s'): %s", nombre_fuente, codigo, exc)
            raise ErrorServicioExterno(
                f"No se pudo establecer una conexión segura con {nombre_fuente}."
            ) from exc
        except requests.ConnectionError as exc:
            logger.warning("Error de conexión en %s ('%s'): %s", nombre_fuente, codigo, exc)
            raise ErrorServicioExterno(f"No fue posible conectarse a {nombre_fuente}.") from exc
        except requests.HTTPError as exc:
            estado = exc.response.status_code if exc.response is not None else "desconocido"
            logger.warning("HTTP %s en %s ('%s')", estado, nombre_fuente, codigo)
            raise ErrorServicioExterno(
                f"{nombre_fuente} respondió con un error (código HTTP {estado})."
            ) from exc
        except requests.RequestException as exc:
            logger.warning("Error de requests en %s ('%s'): %s", nombre_fuente, codigo, exc)
            raise ErrorServicioExterno(
                f"No se pudo completar la solicitud a {nombre_fuente}."
            ) from exc
        except (ValueError, KeyError, IndexError, TypeError, InvalidOperation) as exc:
            logger.warning("Formato inesperado en %s ('%s'): %r", nombre_fuente, codigo, exc)
            raise ErrorServicioExterno(
                f"La respuesta de {nombre_fuente} no tiene el formato esperado."
            ) from exc
        finally:
            logger.info("Consulta a %s finalizada para el indicador '%s'.", nombre_fuente, codigo)

    @staticmethod
    def _extraer_indicador(datos: dict, codigo: str) -> Indicador:
        """Extrae solo los datos relevantes: código, nombre, unidad, valor y fecha."""
        if not isinstance(datos, dict):
            raise ValueError("La respuesta JSON no es un objeto.")

        serie = datos["serie"]
        if not isinstance(serie, list) or not serie:
            raise ValueError("La serie del indicador viene vacía.")
        # No se asume el orden de la serie: se toma el registro con la fecha más reciente.
        registro = max(serie, key=lambda r: str(r["fecha"]))

        valor = Decimal(str(registro["valor"])).quantize(Decimal("0.01"))
        if not valor.is_finite() or abs(valor) >= Decimal("10000000000"):
            raise ValueError("Valor fuera del rango permitido (NUMBER(12,2)).")

        nombre_defecto, unidad_defecto = CATALOGO_INDICADORES[codigo]
        return Indicador(
            codigo=codigo,
            nombre=str(datos.get("nombre") or nombre_defecto)[:100],
            unidad_medida=str(datos.get("unidad_medida") or unidad_defecto)[:30],
            valor=valor,
            fecha=str(registro["fecha"])[:30],
        )