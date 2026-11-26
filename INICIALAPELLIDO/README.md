# EcoTech Solutions – Indicadores económicos (ES3 · TI3021)

Script en Python orientado a objetos que consume `https://mindicador.cl/api/{indicador}`,
exige inicio de sesión (bcrypt) y guarda el historial en OracleDB.

## Estructura
| Archivo | Rol |
|---|---|
| `main.py` | Punto de entrada: login + menú |
| `modelos.py` | Dominio (`Indicador`, `RegistroHistorial`) |
| `servicio_api.py` | Consumo de la API con `requests` (timeout, errores) |
| `conexion.py` | Conexión OracleDB con variables de entorno |
| `repositorio.py` | SQL parametrizado (bind variables) |
| `seguridad.py` | Validaciones y bcrypt |
| `autenticacion.py` | Login |
| `crear_usuario.py` | Registro de usuarios (hash bcrypt) |
| `errores.py` | Excepciones controladas |
| `sql/crear_tablas.sql` | Tablas `historial_indicadores` y `usuarios` |
| `DOCUMENTACION_IA.md` | Revisión crítica del código asistido por IA |

## Puesta en marcha (VS Code, Windows / PowerShell)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

1. Ejecute `sql/crear_tablas.sql` en su OracleDB (SQL Developer o similar).
2. Configure las credenciales **sin escribirlas en el código**, con variables de entorno:
   ```powershell
   $env:ORACLE_USER = "mi_usuario"
   $env:ORACLE_PASSWORD = "mi_password"
   $env:ORACLE_DSN = "localhost:1521/XEPDB1"
   ```
   (Alternativa: copie `.env.example` a `.env` y complételo.)
3. Cree un usuario de la aplicación: `python crear_usuario.py`
4. Ejecute: `python main.py`

Los detalles técnicos de errores se guardan en `app.log`; al usuario solo se le muestran mensajes claros.
