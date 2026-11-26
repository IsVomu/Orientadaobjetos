"""Cliente HTTP para la API pública mindicador.cl (librería oficial `requests`)."""

import logging
from decimal import Decimal, InvalidOperation

import requests

from errores import ErrorServicioExterno
from modelos import Indicador
from seguridad import validar_indicador

logger = logging.getLogger(__name__)


class ClienteMindicador:
    """Consume https://mindicador.cl/api/{indicador} con timeout y manejo de errores."""

    URL_BASE = "https://mindicador.cl/api"
    TIMEOUT_SEGUNDOS = 10

    def __init__(self, timeout: int = TIMEOUT_SEGUNDOS):
        self._timeout = timeout

    def obtener_indicador(self, codigo: str) -> Indicador:
        # Defensa en profundidad: se valida otra vez antes de armar la URL.
        codigo = validar_indicador(codigo)
        url = f"{self.URL_BASE}/{codigo}"

        try:
            respuesta = requests.get(url, timeout=self._timeout)
            respuesta.raise_for_status()
            datos = respuesta.json()
            return self._extraer_indicador(datos, codigo)
        except requests.Timeout as exc:
            logger.warning("Timeout consultando '%s': %s", codigo, exc)
            raise ErrorServicioExterno(
                "El servicio de indicadores tardó demasiado en responder. Intente nuevamente."
            ) from exc
        except requests.ConnectionError as exc:
            logger.warning("Error de conexión consultando '%s': %s", codigo, exc)
            raise ErrorServicioExterno(
                "No fue posible conectarse al servicio. Revise su conexión a internet."
            ) from exc
        except requests.HTTPError as exc:
            estado = exc.response.status_code if exc.response is not None else "desconocido"
            logger.warning("HTTP %s consultando '%s'", estado, codigo)
            raise ErrorServicioExterno(
                f"El servicio respondió con un error (código HTTP {estado})."
            ) from exc
        except requests.RequestException as exc:
            logger.warning("Error de requests consultando '%s': %s", codigo, exc)
            raise ErrorServicioExterno("No se pudo completar la solicitud al servicio.") from exc
        except (ValueError, KeyError, IndexError, TypeError, InvalidOperation) as exc:
            logger.warning("Respuesta con formato inesperado para '%s': %r", codigo, exc)
            raise ErrorServicioExterno(
                "La respuesta del servicio no tiene el formato esperado."
            ) from exc
        finally:
            logger.info("Consulta a la API finalizada para el indicador '%s'.", codigo)

    @staticmethod
    def _extraer_indicador(datos: dict, codigo_solicitado: str) -> Indicador:
        """Extrae solo los datos relevantes: código, nombre, unidad, valor y fecha."""
        if not isinstance(datos, dict):
            raise ValueError("La respuesta JSON no es un objeto.")
        if str(datos["codigo"]).lower() != codigo_solicitado:
            raise ValueError("El código devuelto no coincide con el solicitado.")

        serie = datos["serie"]
        if not serie:
            raise ValueError("La serie del indicador viene vacía.")
        ultimo = serie[0]  # La API entrega primero el valor más reciente.

        valor = Decimal(str(ultimo["valor"])).quantize(Decimal("0.01"))
        if not valor.is_finite() or abs(valor) >= Decimal("10000000000"):
            raise ValueError("Valor fuera del rango permitido (NUMBER(12,2)).")

        return Indicador(
            codigo=str(datos["codigo"]).lower()[:20],
            nombre=str(datos["nombre"])[:100],
            unidad_medida=str(datos["unidad_medida"])[:30],
            valor=valor,
            fecha=str(ultimo["fecha"])[:30],
        )
