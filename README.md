# OSINT Email Dashboard

Herramienta local de OSINT sobre correos electrónicos, alias y contraseñas, construida con FastAPI, httpx asíncrono y un dashboard en JavaScript vanilla.

> **Uso autorizado únicamente.** Consulta solo datos de identidades sobre las que tengas permiso, con fines de auditoría, investigación defensiva o formación. No está pensada para vigilar, acosar ni localizar a terceros.

## Módulos

| Módulo | Qué hace | Fuente |
|---|---|---|
| Validación de correo | Sintaxis con regex y registros MX del dominio | DNS |
| Enumeración de correo | Comprueba si el correo tiene perfil en sitios configurados | `data/sites.json` |
| Contraseñas | Comprueba si una contraseña aparece en filtraciones (k-Anonymity) | Pwned Passwords |
| Alias | Comprueba si un nombre de usuario existe en plataformas | `data/platforms.json` |
| Stream | Eventos de los módulos en tiempo real (SSE) | Interno |
| Exportación | Reportes en JSON o CSV | Interno |

## Requisitos

- Python 3.11 o superior
- Conexión a internet para las consultas externas
- Opcional: Docker Desktop, para ejecutar la aplicación en contenedor

## Instalación (Windows, PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

## Ejecución

```powershell
uvicorn app.main:app --reload
```

Abre `http://127.0.0.1:8000/` para el dashboard, o `http://127.0.0.1:8000/docs` para la documentación de la API.

### Con Docker

```powershell
docker compose up --build
```

El contenedor publica el puerto solo en `127.0.0.1:8000`.

## Tests

```powershell
pytest -v
```

Los tests no hacen peticiones reales: usan transportes simulados (`httpx.MockTransport`).

## Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Estado del servicio |
| POST | `/api/v1/emails/validate` | Sintaxis y registros MX |
| POST | `/api/v1/emails/enumerate` | Enumeración en sitios configurados |
| POST | `/api/v1/passwords/check` | Comprobación de filtraciones |
| POST | `/api/v1/usernames/check` | Existencia de alias en plataformas |
| GET | `/api/v1/stream` | Eventos en tiempo real (SSE) |
| POST | `/api/v1/export` | Exportación JSON o CSV |

## Configuración de fuentes

Las reglas de búsqueda viven en JSON, sin tocar código:

- `data/sites.json`: sitios para la enumeración de correo. Admite `{email_md5}` y `{email}`.
- `data/platforms.json`: plataformas para alias. Admite `{username}` y `not_found_text` para detectar falsos positivos (soft 404).

## Resultados y limitaciones

**Validación de correo.** Un registro MX indica que el dominio acepta correo, pero no que el buzón exista.

**Enumeración y alias.** Cada resultado es uno de estos estados:

- `found`: el código HTTP coincide con la regla y no hay texto de "no existe" en el cuerpo.
- `not_found`: el código indica que no existe, o el cuerpo contiene el texto de error configurado.
- `unknown`: respuestas que no permiten concluir nada, como redirecciones (3xx), bloqueos (403) o límite de peticiones (429). No se siguen las redirecciones para no confundir un alias antiguo con uno vigente.
- `error`: fallo de red o timeout.

Un `unknown` no es un falso negativo: la plataforma no dio una respuesta fiable. Un `found` tampoco es una garantía absoluta, porque depende de que la regla esté bien ajustada para esa plataforma.

**Contraseñas.** Solo se envían al servicio externo los 5 primeros caracteres del hash SHA-1. La comparación del resto se hace en local. La API recibe la contraseña en claro, así que debe usarse únicamente en tu propia máquina. No se registra en logs ni en el stream.

**Filtraciones por correo.** La consulta de filtraciones por correo de Have I Been Pwned requiere una API key de pago, y no está implementada.

## Seguridad

- **No expongas el servidor a la red.** No tiene autenticación. Ejecútalo solo en `127.0.0.1`.
- **El stream es global.** Cualquier cliente conectado recibe todos los eventos. Los eventos no contienen correos, alias ni contraseñas.
- **Los errores de validación no devuelven los datos enviados**, para evitar que una contraseña vuelva en una respuesta de error.
- **La exportación enmascara el correo** (`u***@dominio`) y neutraliza fórmulas en CSV.
- **Cumplimiento de términos.** Revisa los términos de uso de cada sitio que configures. El módulo aplica retardos y concurrencia limitada, pero eso no sustituye a leer las condiciones de cada servicio.

## Estructura

```text
app/
  api/        Endpoints HTTP
  core/       Configuración, eventos y errores
  schemas/    Modelos Pydantic
  services/   Lógica OSINT
data/         Reglas de sitios y plataformas (JSON)
frontend/     Dashboard (HTML, Tailwind, JavaScript)
tests/        Pruebas
```

## Docker

Incluye `Dockerfile` y `docker-compose.yml`. El contenedor se ejecuta con un usuario sin privilegios y publica el puerto solo en `127.0.0.1`.

Validado con Docker Desktop en Windows: el contenedor arranca, el health responde `ok`, el proceso corre como `appuser` y el dashboard funciona dentro de la imagen.