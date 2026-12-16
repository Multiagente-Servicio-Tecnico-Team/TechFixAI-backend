# TechFix.AI — Backend

Sistema multiagente de servicio técnico, ventas y soporte. El frontend (React + Vite) está en
[TechFixAI-frontend](https://github.com/Multiagente-Servicio-Tecnico-Team/TechFixAI-frontend); en producción se publica en https://techfixai.vercel.app
y la API corre en Render (ver [Despliegue](#despliegue)).

TechFix.AI: plataforma para un taller de reparación de equipos. El cliente se registra, inicia sesión y conversa
con agentes LangGraph que orientan sobre fallas y preparan propuestas; los tres patrones consultan repuestos y
guardan tickets y cotizaciones en PostgreSQL. El taller gestiona tickets, inventario, compras, clientes, ventas y
contabilidad, y tiene un asistente administrativo.

El proyecto compara tres patrones multiagente con LangGraph, con herramientas y trazabilidad en LangSmith:
**Orquestador/Supervisor**, **Jerárquico** y **Red Descentralizada**. Comparten frontend, autenticación y el
contrato `POST /api/chat`; la pantalla de [comparación en vivo](#comparación-de-arquitecturas-en-vivo) los
ejecuta lado a lado con el mismo mensaje.

## Módulos

| Módulo | Carpeta | Estado |
| --- | --- | --- |
| Landing, portal del cliente y panel del taller (React) | [TechFixAI-frontend](https://github.com/Multiagente-Servicio-Tecnico-Team/TechFixAI-frontend) | Repositorio propio |
| Cuentas: registro, inicio de sesión, recuperación de contraseña | [`app/accounts/`](app/accounts/README.md) | Integrado |
| API unificada de cuentas y chat | [`app/main.py`](app/main.py) | Integrada |
| Sesión reutilizable y contrato común del chat (`POST /api/chat`) | [`app/chat/`](app/chat/README.md), [`app/main.py`](app/main.py) | Integrados |
| Patrón Jerárquico | [`app/agents/jerarquico/`](app/agents/jerarquico/) | Integrado; consulta y persistencia PostgreSQL |
| Patrón Orquestador/Supervisor | [`app/agents/orquestador/`](app/agents/orquestador/) | Integrado; consulta y persistencia PostgreSQL |
| Patrón de Red Descentralizada | [`app/agents/decentralized/`](app/agents/decentralized/) | Integrado; consulta y persistencia PostgreSQL con los mismos repositorios |
| Comparación de arquitecturas en vivo (SSE, solo ADMIN) | [`app/adapters/patterns/compare.py`](app/adapters/patterns/compare.py), [`app/adapters/api/chat_compare.py`](app/adapters/api/chat_compare.py) | Integrada; sin escritura en la base |
| Asistente administrativo (texto, voz y PDF adjunto) | [`app/adapters/api/admin_chat.py`](app/adapters/api/admin_chat.py), [`app/infrastructure/admin_chat.py`](app/infrastructure/admin_chat.py) | Integrado; los cambios se proponen y se confirman |
| Tickets, inventario y movimientos de stock | `app/adapters/api/admin_tickets.py`, `app/adapters/api/inventory.py` | Integrados |
| Compras, órdenes de compra y proveedores | `app/adapters/api/purchases.py`, `app/adapters/api/purchase_orders.py` | Recepción explícita para incrementar stock |
| Clientes comerciales, cotizaciones y ventas | `app/adapters/api/customers.py`, `app/adapters/api/sales_quotes.py` | Integrados; consulta de DNI/RUC en [docs/39](docs/39-consulta-reniec-sunat.md) |
| Contabilidad: asientos, PCGE, periodos, informes, perfil de empresa y PLE (Libro Diario 5.1) | `app/adapters/api/accounting.py`, `app/adapters/exports/ple_service.py` | Integrada; el PLE exige el RUC de la empresa ([docs/38](docs/38-perfil-empresa-ple.md)) |
| Correo transaccional (SMTP) | `app/email/` | Integrado |
| Evaluación del RAG | [`rag_eval/`](rag_eval/README.md) | Herramienta aparte, fuera de la API |

### Registro de compras a proveedores

El contrato HTTP se mantiene en [`specs/006-registro-compras-proveedores/contracts/purchases.openapi.yaml`](specs/006-registro-compras-proveedores/contracts/purchases.openapi.yaml). La feature registra comprobantes, método y estado de pago, recepciones y movimientos auditables; no genera asientos contables ni PLE.

La base se instala con [`sql/esquema-vacio-produccion.sql`](sql/esquema-vacio-produccion.sql) (esquema completo, sin filas) y [`sql/seeds/datos-iniciales.sql`](sql/seeds/datos-iniciales.sql) (ADMIN por defecto, inventario y PCGE). Una base existente se actualiza con los scripts de [`sql/migrations/`](sql/migrations/) (hoy 018 a 021: perfil de empresa, identidad del cliente, prefijo telefónico y límites de importes, y contacto del proveedor), que se registran en `schema_migrations`. Pasos en [`sql/README.md`](sql/README.md).

### Clientes, tickets de servicio y ventas directas

La feature backend en [`specs/007-gestion-clientes-comerciales/`](specs/007-gestion-clientes-comerciales/) separa `users` (cuentas) de `customers` (identidad comercial). Los tickets son para servicio; una cotización de venta puede existir sin ticket. Aceptarla reserva stock; solo ADMIN confirma el pago y crea la venta. La respuesta de `POST /api/chat` incluye `quote_id` cuando el patrón guardó una cotización.

La BD tiene `customers`, perfil comercial vinculado a la cuenta del portal y relaciones comerciales obligatorias; se conservaron las columnas legacy durante compatibilidad. Se eliminaron los ocho tickets `SALE` de prueba aprobados y sus dependientes confirmados. El Orquestador aún no clasifica compras directas.

## Integración de patrones

El chat React permite seleccionar Jerárquico, Orquestador o Descentralizado antes
del primer mensaje. Cada conversación conserva el patrón elegido; para cambiarlo
hay que iniciar otra. El backend aplica `SessionGuard` a `GET /api/chat/patterns` y
`POST /api/chat`, identifica al cliente mediante la cookie autenticada y pasa el
UUID de conversación como `thread_id` de LangGraph.

Los tres patrones reciben el mismo `ServiceRepository` y el mismo adaptador de cotizaciones
de venta, así que consultan inventario y guardan tickets y cotizaciones en PostgreSQL. Cada
uno conserva su topología: supervisores por equipo (Jerárquico), un supervisor único
(Orquestador) o pares que se transfieren el trabajo (Red Descentralizada).

## Comparación de arquitecturas en vivo

`POST /api/admin/chat/compare/stream` (solo ADMIN) ejecuta en paralelo los tres patrones con
el mismo mensaje y transmite por SSE sus pasos: agente o nodo y la decisión que tomó, cada
llamada al modelo (duración y tokens) y cada consulta o escritura, más métricas y ganadores
(más rápida y menos pasos). La pantalla está en `/taller/asistente/comparar` del frontend.

- Es una ejecución real: grafos de `app/agents/`, llamadas a Groq y lecturas de la base.
- No escribe en la base: cada patrón usa una transacción que se deshace al terminar
  (`app/adapters/persistence/sandbox_session.py`); tickets y cotizaciones aparecen como
  «propuesta, no guardada».
- Los resúmenes solo muestran identificadores, códigos, montos y valores enumerados.
- Límite de 60 s por patrón, cancelación al cerrar la conexión y una comparación a la vez
  por ADMIN. Las tres comparten la cuota de Groq, así que los tiempos incluyen esa competencia.

LangSmith recibe la etiqueta del patrón y el UUID de conversación; el
código configura el cliente con entradas y salidas ocultas y redacta el texto de
errores. No se incluyen correo ni texto del usuario en los metadatos explícitos.
La integración con servicios reales de Groq, PostgreSQL y LangSmith requiere
configurar el entorno local.

Ver [`spec/06-integracion-patrones.md`](spec/06-integracion-patrones.md) y
[`docs/06-integracion-patrones.md`](docs/06-integracion-patrones.md) para alcance,
decisiones, validación y limitaciones del bloque.

## Chat por voz (backend)

`POST /api/chat/audio` recibe `multipart/form-data` autenticado por la misma cookie
que el chat escrito. El backend transcribe con Groq `whisper-large-v3-turbo` y entrega
el texto normalizado al caso de uso compartido de los tres patrones. No persiste el
archivo; conserva respuestas exitosas para idempotencia durante diez minutos y aplica
un limite de cinco envios por cliente por minuto.

La funcion permanece desactivada hasta configurar `AUDIO_TRANSCRIPTION_ENABLED=true`.
Usa el `GROQ_API_KEY` existente. Si LangSmith esta habilitado, ambas opciones
`LANGSMITH_HIDE_INPUTS` y `LANGSMITH_HIDE_OUTPUTS` deben ser `true`. Los limites
ajustables y sus valores por defecto estan en `.env.example`. El contrato HTTP
canonico esta en
[`specs/002-transcripcion-audio/contracts/audio-chat.openapi.yaml`](specs/002-transcripcion-audio/contracts/audio-chat.openapi.yaml);
detalles de ejecucion en [`app/chat/README.md`](app/chat/README.md).

## Arquitectura

```text
 Navegador (React + Vite, repositorio TechFixAI-frontend)
   │ cuentas: /auth/*       │ chat: /api/chat
   ▼                        ▼
 API unificada (app/main.py): cuentas + patrones LangGraph
   │ cookie HttpOnly compartida; SessionGuard valida la sesión
   ▼
 PostgreSQL: users · recovery_tokens · tickets · quotes · spare_parts …   ◀── grafo LangGraph del patrón
                                                                             │ herramientas · LangSmith
```

### Capas (Clean Architecture)

```text
 adapters/api (FastAPI) ──▶ application (casos de uso) ──▶ domain (entidades y reglas)
 adapters/patterns ─┐            ▲ puertos (ports.py)
 adapters/persistence ┼──────────┘ implementan los puertos
 adapters/llm ──────┘
 infrastructure/chat_app.py: raíz de composición (conecta todo)
```

- `domain` y `application` no importan FastAPI, SQLAlchemy, LangGraph ni Groq; lo comprueba
  `tests/unit/architecture/test_layers.py`.
- Cada patrón se consume como un servicio con el puerto `ChatPattern`: un adaptador por patrón
  (`adapters/patterns/`) arma su estado inicial, invoca su grafo de `app/agents/` y convierte su estado final
  en un `PatternReply` común (patrón Adaptador + método plantilla en `base.py` + registro en `registry.py`).
- Reglas de la conversación (dueño, patrón fijo, presupuesto pendiente, 20 mensajes por minuto) en el caso de uso
  `SendChatMessage`; los importes usan `Decimal` (`domain/money.py`).

- La identidad del cliente sale siempre de la cookie firmada; el chat nunca pide el correo.
- La administración de tickets (`/api/admin/tickets` y `/api/admin/customers`) exige cookie de sesión de rol `ADMIN`; el backend rechaza clientes y técnicos con `403`.
- Gestión administrativa de tickets (`/api/admin/tickets` y `/api/admin/customers`) exige una cookie de sesión de rol `ADMIN`; el backend rechaza clientes y técnicos con `403`.
- Cada patrón expone el mismo `POST /api/chat`, así el frontend funciona con cualquiera de ellos. La guía para
  conectar un patrón está en [`app/chat/README.md`](app/chat/README.md).

## Estructura

```text
app/
├── accounts/        API de cuentas (FastAPI): /registro, /login, /logout, /me, /recuperar, /restablecer
├── main.py          Punto único de entrada: monta cuentas en /auth y chat en /api/*
├── domain/          Entidades y reglas: presupuesto, ticket, respuesta del patrón, dinero (Decimal), errores
├── application/     Casos de uso (SendChatMessage, ListCustomerTickets), registro de conversaciones y puertos
├── adapters/
│   ├── api/            Rutas HTTP: chat, asistente administrativo, comparación, tickets, inventario, compras, clientes, ventas y contabilidad
│   ├── patterns/       Un adaptador por patrón LangGraph + base común + registro + comparación en vivo
│   ├── persistence/    Repositorios PostgreSQL y sesiones sin escritura de la comparación
│   ├── exports/        Exportación PLE (Libro Diario 5.1)
│   └── llm/            Trazas de LangSmith con contenido oculto
├── infrastructure/  Raíz de composición (chat_app.py)
├── chat/            Contrato JSON de /api/chat (ChatIn/ChatOut) y patrón de referencia
├── agents/
│   ├── jerarquico/     Supervisor, soporte, ventas, almacén, RAG y persistencia
│   ├── orquestador/    Supervisor, agentes, herramientas y recuperación
│   ├── decentralized/ Red descentralizada: pares que se transfieren el trabajo, con persistencia PostgreSQL
│   └── sales.py        Agente previo de ventas de demostración (Decimal)
├── database/        Conexión SQLAlchemy a PostgreSQL
├── email/           Servicio SMTP y plantillas
└── tracing.py       Trazas locales JSONL sin contenido de los mensajes
postman/             Colección de la API de cuentas
tests/
├── unit/            Sin red ni base de datos: domain, application, adapters, architecture, agents, accounts
├── integration/     API con TestClient y SQLite, grafos con modelos simulados
└── e2e/             Servicios reales: Groq, PostgreSQL, SMTP y navegador
```

## Requisitos

- Python 3.12
- Node.js 18 o superior (solo para ejecutar el frontend)
- PostgreSQL 16 o 17, instalado con los scripts de [`sql/`](sql/README.md)
- Claves de Groq y LangSmith para los patrones con LLM

## Configuración

Copiar `.env.example` a `.env` y completar:

| Variable | Uso |
| --- | --- |
| `DATABASE_URL` | `postgresql+pg8000://USUARIO:CLAVE@localhost:5432/techfix` |
| `AUTH_SECRET` | Secreto para firmar la cookie; el mismo en la API de cuentas y en la del patrón |
| `AUTH_SECURE_COOKIE` | `false` solo en `localhost` sin HTTPS |
| `FRONTEND_ORIGINS`, `FRONTEND_URL` | Origen del frontend (`http://localhost:5173`) |
| `MAIL_MODE` | `outbox` guarda los correos en `OUTBOX_DIR`; `smtp` usa las variables `SMTP_*` |
| `GROQ_API_KEY`, `GROQ_MODEL` | Clave y modelo de Groq para los agentes de los patrones y el asistente administrativo |
| `DECOLECTA_API_TOKEN` | Consulta de DNI (RENIEC) y RUC (SUNAT); solo en el backend ([docs/39](docs/39-consulta-reniec-sunat.md)) |
| `LANGSMITH_API_KEY`, `LANGSMITH_TRACING`, `LANGSMITH_PROJECT` | Trazabilidad en LangSmith |
| `LANGSMITH_HIDE_INPUTS`, `LANGSMITH_HIDE_OUTPUTS` | Ocultamiento de contenido en las trazas |
| `RAG_RETRIEVAL_MODE` | `lexical` por defecto; `hybrid` combina búsqueda léxica y vectorial |
| `RAG_VECTOR_BACKEND` | `local` usa `data/chroma`; `cloud` conecta con Chroma Cloud |
| `CHROMA_PERSIST_DIRECTORY` | Ruta local alternativa, útil para montar un disco persistente de Render |
| `CHROMA_API_KEY`, `CHROMA_TENANT`, `CHROMA_DATABASE` | Credenciales de Chroma Cloud; se configuran como secretos en Render |

El archivo único `requirements.txt` reúne las dependencias de API, agentes, RAG,
Streamlit y pruebas. Instálalas desde la raíz del backend con:

```powershell
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

El chat usa búsqueda léxica compartida por defecto. Para probar el modo híbrido
local, establece `RAG_RETRIEVAL_MODE=hybrid` y `RAG_VECTOR_BACKEND=local`, y crea
o actualiza el índice:

```powershell
.\.venv\Scripts\python.exe -m app.rag.ingest
```

La ingesta descarga el modelo FastEmbed la primera vez y guarda el índice en
`CHROMA_PERSIST_DIRECTORY` (por defecto `data/chroma/`, excluido de Git). Para usar Chroma Cloud, configura
`RAG_VECTOR_BACKEND=cloud`, `CHROMA_API_KEY`, `CHROMA_TENANT` y `CHROMA_DATABASE`,
ejecuta el mismo comando de ingesta para cargar la colección y luego activa
`RAG_RETRIEVAL_MODE=hybrid`. Mantén la API key únicamente en secretos del entorno.
La función de embeddings sigue ejecutándose en el backend con FastEmbed. Si
cambian los documentos, vuelve a ejecutar la ingesta para sincronizar la colección.

El frontend ([TechFixAI-frontend](https://github.com/Multiagente-Servicio-Tecnico-Team/TechFixAI-frontend)) usa un `.env` propio con una sola
variable, `VITE_API_URL` (en local, `http://localhost:8000`); cada cliente agrega su prefijo
(`/auth`, `/api/...`). Vite la carga al iniciar, así que reinicia el servidor frontend después
de modificarla. En producción el frontend usa siempre el proxy `/backend` del mismo origen.

## Puesta en marcha

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

```bash
.venv/Scripts/python -m uvicorn app.main:app --host localhost --port 8000
```

Para la interfaz, clonar [TechFixAI-frontend](https://github.com/Multiagente-Servicio-Tecnico-Team/TechFixAI-frontend) y ejecutar `npm install` y `npm run dev`.
Abrir http://localhost:5173. El proceso unificado expone las rutas de cuentas
en `/auth/*` y el chat en `/api/chat`; ambos clientes usan el mismo host y puerto.
Para los endpoints independientes, ver la documentación de sus módulos.

## Pruebas

Para recorrer manualmente las capacidades disponibles desde el chat, consulta la
[guía de pruebas del patrón jerárquico](docs/22-guia-pruebas-manuales-jerarquico.md).

```bash
.venv/Scripts/python -m pytest -q
```

```bash
.venv/Scripts/python -m pytest tests/e2e -q
```

- Sin argumentos, `pytest` ejecuta la suite aislada (`tests/unit`, `tests/integration` y `tests/contract`, definido en `pytest.ini`). Escenarios, datos y resultados por carpeta en [`tests/README.md`](tests/README.md).
- Última corrida local (2026-12-16): 761 pruebas, 744 aprobadas, 13 omitidas y 4 fallidas. Las 4 fallidas son de `tests/integration/test_pattern_api.py` y dependen de un PostgreSQL real, aunque están en la suite aislada (detalle en `tests/README.md`).
- `tests/e2e` usa servicios reales (Groq, PostgreSQL, SMTP); `test_database.py` y `test_email.py` son scripts
  manuales y `browser.cjs` con `serve_portal.py` prueban el portal en un navegador.
- API de cuentas con Postman o Newman: `npx newman run postman/techfix-auth.postman_collection.json`.

## Seguridad

- Contraseñas con bcrypt; nunca se guardan, devuelven ni registran en texto plano.
- Sesión en cookie `HttpOnly` y `SameSite=Lax`, firmada; restablecer la contraseña cierra las sesiones abiertas.
- Importes con `Decimal`; los precios salen del catálogo de prueba.
- Las trazas y los registros no guardan mensajes, credenciales ni textos de excepciones.

## Despliegue

| Pieza | Dónde | Notas |
| --- | --- | --- |
| Frontend | Vercel · https://techfixai.vercel.app | `vercel.json` reenvía `/backend/*` a la API, así la cookie de sesión es del mismo origen |
| Backend | Render (Web Service) · https://techfixai-backend-5fb7.onrender.com | Un solo proceso: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`; Python 3.12; verificar con `/docs` |
| Base de datos | PostgreSQL 16 o 17 | Instalación y migraciones con los scripts de [`sql/`](sql/README.md) |

Orden para publicar una versión: respaldar la base, aplicar las migraciones pendientes, cargar las variables
nuevas en Render, publicar el backend, esperar a que `/docs` responda y recién entonces publicar el frontend.
En producción: `AUTH_SECURE_COOKIE=true`, `FRONTEND_URL` y `FRONTEND_ORIGINS` con el dominio de Vercel y
`MAIL_MODE=smtp`. La configuración del servicio de Render no está versionada en este repositorio (no hay
`render.yaml`); confirma comandos y rama en su panel. Los secretos se cargan solo en los paneles de Render y Vercel.

## Contribuir

- Una rama por tarea y Pull Request hacia `develop`; no subir directamente a `main` ni a `develop`.
- Mensajes con *conventional commits* en español: `feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`.
- Antes de abrir el PR: traer `develop` a la rama, resolver conflictos y pasar las pruebas.
- Lee [`AGENTS.md`](AGENTS.md), [`features.md`](features.md) (responsables por carpeta) y [`memory.md`](memory.md) antes de empezar.

## Limitaciones actuales

- Las conversaciones, el bloqueo entre patrones, los borradores del asistente administrativo y la comparación de
  arquitecturas residen en memoria del proceso; ejecutar una sola instancia.
- En el plan gratuito de Render el servicio se suspende sin tráfico (la primera petición tarda unos 40 s) y el disco
  es efímero: los correos en modo `outbox` y un índice Chroma local no persisten.
- `npm audit --omit=dev` reporta dos vulnerabilidades moderadas en React Router; el arreglo sugerido por npm
  salta a la versión 7 y requiere evaluar cambios incompatibles antes de aplicarlo.

## Especificación de paridad multiagente

Las tres topologías se conservan para la evaluación académica y comparten el perfil del modelo, el RAG (fuentes,
secciones, versiones y nivel de confianza; el FAQ con datos ficticios se etiqueta como demostrativo) y los nueve
roles del cliente: FAQ, soporte de hardware y de software, almacén, ventas, facturación, logística, garantía y
reembolsos (feature 011). Las compras a proveedores son solo para ADMIN y no se hacen desde el chat del cliente.
Historial y decisiones en [`specs/001-patrones-multiagente-coherentes/`](specs/001-patrones-multiagente-coherentes/tasks.md),
[`specs/011-chat-multirole-patrones/`](specs/011-chat-multirole-patrones/) y [`memory.md`](memory.md).
