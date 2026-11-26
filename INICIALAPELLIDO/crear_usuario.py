"""Registro de usuarios de la aplicación (se ejecuta una vez por usuario).

La contraseña se pide sin eco (getpass) y solo se guarda su hash bcrypt.
Uso:  python crear_usuario.py
"""

import getpass
import logging

from conexion import cargar_dotenv_si_existe
from errores import ErrorAplicacion, ErrorValidacion
from repositorio import UsuarioRepositorio
from seguridad import hashear_contrasena, validar_contrasena_nueva, validar_usuario


def main() -> None:
    cargar_dotenv_si_existe()
    logging.basicConfig(filename="app.log", level=logging.INFO, encoding="utf-8")
    print("=== REGISTRO DE USUARIO ===")
    try:
        usuario = validar_usuario(input("Nombre de usuario: "))
        contrasena = validar_contrasena_nueva(getpass.getpass("Contraseña: "))
        if contrasena != getpass.getpass("Repita la contraseña: "):
            raise ErrorValidacion("Las contraseñas no coinciden.")

        UsuarioRepositorio().crear(usuario, hashear_contrasena(contrasena))
        print(f"Usuario '{usuario}' creado correctamente.")
    except ErrorAplicacion as exc:
        print(f"[!] {exc.mensaje}")
    except (KeyboardInterrupt, EOFError):
        print("\nOperación cancelada.")


if __name__ == "__main__":
    main()
