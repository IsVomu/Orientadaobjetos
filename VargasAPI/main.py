"""EcoTech Solutions - Consulta de indicadores económicos (ES3 TI3021).

Flujo: login (bcrypt) -> menú -> consulta a mindicador.cl -> persistencia en OracleDB.
"""

import getpass
import logging

from autenticacion import Autenticador
from conexion import cargar_dotenv_si_existe
from errores import ErrorAplicacion, ErrorBaseDatos, ErrorConfiguracion
from repositorio import IndicadorRepositorio, UsuarioRepositorio
from seguridad import INDICADORES_PERMITIDOS, validar_indicador
from servicio_api import ClienteIndicadores

MAX_INTENTOS_LOGIN = 3

logger = logging.getLogger(__name__)


def configurar_logging() -> None:
    """Los detalles técnicos van al archivo de log, no a la pantalla del usuario."""
    logging.basicConfig(
        filename="app.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        encoding="utf-8",
    )


class AplicacionIndicadores:
    def __init__(self) -> None:
        self._usuarios = UsuarioRepositorio()
        self._historial = IndicadorRepositorio()
        self._autenticador = Autenticador(self._usuarios)
        self._cliente = ClienteIndicadores()
        self._usuario_actual = ""

    # ---------------------------------------------------------------- login
    def iniciar_sesion(self) -> bool:
        print("=== INICIO DE SESIÓN ===")
        for intento in range(1, MAX_INTENTOS_LOGIN + 1):
            try:
                usuario = input("Usuario: ")
                contrasena = getpass.getpass("Contraseña: ")
                self._usuario_actual = self._autenticador.autenticar(usuario, contrasena)
                print(f"\nBienvenido/a, {self._usuario_actual}.")
                return True
            except (ErrorConfiguracion, ErrorBaseDatos) as exc:
                print(f"[!] {exc.mensaje}")
                return False  # Sin BD o sin configuración no se puede continuar.
            except ErrorAplicacion as exc:
                print(f"[!] {exc.mensaje}")
                print(f"    Intentos restantes: {MAX_INTENTOS_LOGIN - intento}")
        print("Se superó el máximo de intentos. El programa se cerrará.")
        return False

    # ----------------------------------------------------------------- menú
    @staticmethod
    def _mostrar_menu() -> None:
        print("\n=== MENÚ PRINCIPAL ===")
        print("1. Consultar indicador económico")
        print("2. Ver historial de mis consultas")
        print("3. Salir")

    def _consultar_indicador(self) -> None:
        print("Indicadores disponibles: " + ", ".join(INDICADORES_PERMITIDOS))
        codigo = validar_indicador(input("Indicador a consultar: "))

        indicador = self._cliente.obtener_indicador(codigo)
        print("\n--- Resultado ---")
        print(f"Indicador : {indicador.nombre} ({indicador.codigo})")
        print(f"Valor     : {indicador.valor:,.2f} {indicador.unidad_medida}")
        print(f"Fecha     : {indicador.fecha}")

        try:
            self._historial.guardar(indicador, self._usuario_actual)
            print("Consulta guardada en el historial.")
        except ErrorBaseDatos as exc:
            # La consulta a la API fue exitosa; solo falló el guardado.
            print(f"[!] {exc.mensaje} (el valor mostrado arriba no quedó registrado).")

    def _ver_historial(self) -> None:
        filtro = input("Filtrar por indicador (Enter = todos): ").strip()
        codigo = validar_indicador(filtro) if filtro else None
        registros = self._historial.listar(self._usuario_actual, codigo)

        if not registros:
            print("No hay consultas registradas.")
            return
        print(f"\n{'ID':<5}{'Indicador':<10}{'Valor':>14}  {'Unidad':<12}{'Fecha indicador':<26}Registrada")
        for r in registros:
            print(
                f"{r.id_consulta:<5}{r.codigo:<10}{r.valor:>14,.2f}  "
                f"{r.unidad_medida:<12}{r.fecha_indicador:<26}{r.fecha_registro}"
            )

    # ------------------------------------------------------------- ejecución
    def ejecutar(self) -> None:
        print("=== ECOTECH SOLUTIONS · Indicadores económicos ===\n")
        if not self.iniciar_sesion():
            return

        while True:
            self._mostrar_menu()
            opcion = input("Seleccione una opción: ").strip()
            try:
                if opcion == "1":
                    self._consultar_indicador()
                elif opcion == "2":
                    self._ver_historial()
                elif opcion == "3":
                    print("Sesión finalizada. ¡Hasta luego!")
                    break
                else:
                    print("Opción no válida. Ingrese 1, 2 o 3.")
            except ErrorAplicacion as exc:
                print(f"[!] {exc.mensaje}")
            except Exception:  # Red de seguridad: el programa no debe cerrarse abruptamente.
                logger.exception("Error inesperado en el menú")
                print("[!] Ocurrió un error inesperado. La operación fue cancelada (ver app.log).")


def main() -> None:
    cargar_dotenv_si_existe()
    configurar_logging()
    try:
        AplicacionIndicadores().ejecutar()
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma finalizado por el usuario.")


if __name__ == "__main__":
    main()
