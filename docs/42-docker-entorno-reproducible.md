# 42. Entorno reproducible con Docker

Pedido del profesor: «corridas con Docker para repetir el entorno, y la clave de Groq la guardas tú
en tu terminal, no en el chat». Con estos archivos cualquiera levanta el mismo entorno (Python 3.12,
las dependencias de `requirements.txt` y PostgreSQL 16 con el esquema vigente) sin instalar nada más
que Docker.

| Archivo | Qué hace |
| --- | --- |
| `Dockerfile` | Imagen del backend: Python 3.12, `pip install -r requirements.txt` y `uvicorn app.main:app` |
| `.dockerignore` | Excluye `.env`, entornos virtuales, `.git`, evidencias y logs: ninguna clave entra en la imagen |
| `docker-compose.yml` | `db` (PostgreSQL 16 con `sql/esquema-vacio-produccion.sql`), `backend` (puerto 8000) y `tests` (suite aislada, opcional) |

## 1. Las claves van en tu terminal

Las claves **no** se escriben en ningún archivo del repositorio ni se comparten por chat. Se definen
en la sesión del terminal desde la que se ejecuta Docker y desaparecen al cerrarla.

```powershell
$env:GROQ_API_KEY = "tu clave de Groq"
$env:AUTH_SECRET  = "una cadena aleatoria de 32 caracteres o más"
# Opcional, para la consulta de DNI/RUC:
$env:DECOLECTA_API_TOKEN = "tu token"
```

En bash: `export GROQ_API_KEY=... AUTH_SECRET=...`. Si falta alguna obligatoria, `docker compose`
se detiene con un mensaje que dice cuál.

## 2. Levantar el entorno

```powershell
docker compose up --build
```

- La API queda en http://localhost:8000 (comprobar con http://localhost:8000/docs).
- PostgreSQL queda en `localhost:5433` (usuario `postgres`, contraseña local `techfix-local`, base
  `multiagentedb`). Esa contraseña solo existe en el contenedor; no se usa en producción.
- El esquema se crea la primera vez. Para cargar el ADMIN, el inventario y el PCGE, ejecutar el seed
  como indica `sql/README.md`, conectando a `localhost:5433`.
- El frontend se ejecuta aparte (`npm run dev` en TechFixAI-frontend) con `VITE_API_URL=http://localhost:8000`.

Para empezar desde cero (borra la base del contenedor): `docker compose down -v`.

## 3. Repetir la suite de pruebas

```powershell
docker compose --profile tests run --rm tests
```

Ejecuta `python -m pytest -q` (unit, integration y contract) dentro de la misma imagen. Las 4 pruebas
de `tests/integration/test_pattern_api.py` que dependen de un PostgreSQL real también fallan aquí
(ver `tests/README.md`).

## Limitaciones

- No se pudo ejecutar en el equipo donde se preparó (no tiene Docker instalado). La configuración se
  armó a partir de `requirements.txt`, `app/main.py`, `app/settings.py` y `sql/README.md`; la primera
  persona que la ejecute debe confirmar que `docker compose up --build` y la suite terminan bien.
- Las llamadas a Groq son reales y consumen la cuota de la clave usada.
- La imagen instala todo `requirements.txt` (API, RAG y pruebas), así que pesa más que una imagen
  solo de producción.
