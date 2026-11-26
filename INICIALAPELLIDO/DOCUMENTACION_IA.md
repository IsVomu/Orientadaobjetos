# DOCUMENTACION_IA – Revisión crítica de código asistido por IA

**Asignatura:** TI3021 Programación Orientada a Objeto Seguro · **Evaluación:** ES3
**Herramienta de IA utilizada:** Claude (Anthropic)
**Funcionalidades críticas revisadas:** consumo de API, autenticación e inserción en OracleDB

---

## 1. Qué se solicitó (Prompt)

> «Genera un script en Python que consuma la API https://mindicador.cl/api/{indicador} con requests, permita
> elegir un indicador (dolar, euro, uf, utm, ipc), tenga un login de usuario y guarde el resultado
> (código, nombre, unidad, valor y fecha) en una tabla de OracleDB con la librería oracledb.»

## 2. Qué generó la IA (borrador inicial)

El borrador inicial era funcional pero ingenuo (resumen representativo):

```python
import requests, oracledb

conn = oracledb.connect(user="system", password="oracle123", dsn="localhost/XE")   # credenciales en el código

USUARIOS = {"admin": "1234"}                                                       # contraseñas en texto plano

def login():
    return USUARIOS.get(input("usuario: ")) == input("clave: ")

def consultar(indicador):
    datos = requests.get("https://mindicador.cl/api/" + indicador).json()         # sin timeout, sin validar
    v = datos["serie"][0]
    cur = conn.cursor()
    cur.execute(f"INSERT INTO historial_indicadores (codigo_indicador, valor) "
                f"VALUES ('{datos['codigo']}', {v['valor']})")                     # SQL concatenado
    conn.commit()
```

## 3. Riesgos detectados

| # | Riesgo / mala práctica | Impacto |
|---|---|---|
| 1 | Credenciales de OracleDB **hardcodeadas** | Exposición de secretos en el código y en el repositorio |
| 2 | Contraseñas de usuarios en **texto plano** | Si se filtra el código/BD, se exponen todas las claves |
| 3 | **Concatenación de SQL** (f-string) | Inyección SQL |
| 4 | `requests.get` **sin `timeout`** | El programa puede quedar bloqueado indefinidamente |
| 5 | Sin `raise_for_status()` | Se procesan respuestas de error (404/500) como si fueran datos |
| 6 | **Sin validación de entradas** (indicador libre, credenciales vacías) | Consultas arbitrarias a la API, entradas inesperadas |
| 7 | Sin `try/except/finally` | Cierre abrupto con traza técnica visible al usuario |
| 8 | Sin `rollback()` ni cierre de cursor/conexión | Transacciones colgadas, fuga de recursos |
| 9 | Todo en un solo archivo, sin separar dominio / API / repositorio | Código difícil de mantener y auditar |
| 10 | Sin datos de trazabilidad (`usuario_consulta`) ni log | No se sabe quién consultó ni qué falló |
| 11 | Login sin límite de intentos ni mensajes genéricos | Fuerza bruta y enumeración de usuarios |

## 4. Qué se modificó / descartó

| Riesgo | Cambio en la versión final | Archivo |
|---|---|---|
| 1 | Credenciales leídas con `os.environ.get()` (`ORACLE_USER`, `ORACLE_PASSWORD`, `ORACLE_DSN`); error claro si faltan. Se descartó todo valor literal. | `conexion.py` |
| 2 | Tabla `usuarios` con hash `bcrypt.hashpw`; verificación con `bcrypt.checkpw`. Se descartó el diccionario en texto plano. | `seguridad.py`, `autenticacion.py`, `crear_usuario.py` |
| 3 | Todas las sentencias `INSERT`/`SELECT` usan bind variables (`:codigo`, `:valor`, `:usuario`, …). Se descartó la concatenación. | `repositorio.py` |
| 4–5 | `requests.get(url, timeout=10)` + `raise_for_status()` antes de `.json()`. | `servicio_api.py` |
| 6 | Lista blanca de indicadores (`dolar, euro, uf, utm, ipc`) validada antes de llamar a la API (y otra vez dentro del cliente); credenciales no vacías; usuario con regex; política de contraseña nueva. | `seguridad.py` |
| 7 | `try/except/finally` con excepciones específicas: `Timeout`, `ConnectionError`, `HTTPError`, `RequestException`, `ValueError`, `KeyError`, `oracledb.DatabaseError`. Mensajes amigables sin trazas. | `servicio_api.py`, `repositorio.py`, `main.py` |
| 8 | `rollback()` ante `DatabaseError`; cursor y conexión se cierran siempre en `finally`. | `repositorio.py` |
| 9 | Arquitectura por capas: dominio (`modelos.py`), API (`servicio_api.py`), conexión (`conexion.py`), repositorio (`repositorio.py`), seguridad y menú separados. | todos |
| 10 | Columna `usuario_consulta` poblada con el usuario autenticado; `logging` a `app.log` sin contraseñas. | `main.py`, `repositorio.py` |
| 11 | Máximo 3 intentos, mensaje único «Usuario o contraseña incorrectos» y hash señuelo para igualar tiempos cuando el usuario no existe. | `main.py`, `autenticacion.py` |

Mejoras adicionales: validación del JSON (código devuelto coincide con el solicitado, serie no vacía, valor dentro de `NUMBER(12,2)`), uso de `Decimal` para valores monetarios y `getpass` para no mostrar la contraseña en pantalla.

## 5. Justificación técnica

- **Seguridad:** sacar los secretos del código evita filtraciones por el repositorio; bcrypt (con sal y costo adaptable) hace inviable recuperar contraseñas desde la BD; las bind variables separan datos de instrucciones SQL y eliminan la inyección; la lista blanca impide consultar rutas arbitrarias de la API.
- **Estabilidad:** el `timeout` evita bloqueos, `raise_for_status()` impide procesar respuestas inválidas, y las excepciones específicas permiten responder con mensajes claros sin cerrar el programa. `rollback()` y el cierre en `finally` mantienen la BD consistente y sin fugas de recursos. Si la API funciona pero falla el guardado, el usuario igual ve el resultado.
- **Trazabilidad y mantenibilidad:** el registro del usuario que consulta, el log técnico separado de los mensajes al usuario y la separación en capas facilitan auditar, probar y extender el sistema.
- **Criterio propio:** el código de la IA no se aceptó tal cual; se auditó línea por línea contra los criterios 3.1.1 a 3.1.4 de la guía y se reescribió donde presentaba riesgos.
