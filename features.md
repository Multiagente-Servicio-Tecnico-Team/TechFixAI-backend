# Funcionalidades del backend

Qué existe, dónde está, quién lo mantiene y en qué estado. Actualízalo cuando agregues o cambies una
funcionalidad. Estado al 2026-10-20 (rama `develop`).

## Responsables por carpeta

| Carpeta | Responsable principal | También participan |
| --- | --- | --- |
| `app/accounts/` (registro, login, recuperación, sesión) | SebasBazauri | jsalinas4 |
| `app/chat/` (contrato de `/api/chat`, patrón de referencia) | SebasBazauri | jsalinas4 |
| `app/main.py` (API unificada; único punto de entrada) | jsalinas4 | SebasBazauri, johstevnn |
| `app/agents/jerarquico/` (patrón Jerárquico) | jsalinas4 | — |
| `app/agents/orquestador/` (patrón Orquestador) | johstevnn | jsalinas4 |
| `app/agents/decentralized/` (Red descentralizada) | Jose Saldaña | jsalinas4 |
| `app/database/` (repositorio PostgreSQL) | jsalinas4 | Jose Saldaña, johstevnn |
| `app/rag/` (ingesta y búsqueda vectorial) | Jose Saldaña | — |
| `app/email/` (correo SMTP) | SebasBazauri | Jose Saldaña |
| `sql/` (esquema de base de datos) | jsalinas4 | — |
| `postman/` (colección de cuentas) | SebasBazauri | — |

## Funcionalidades

| Funcionalidad | Dónde | Estado | Pruebas |
| --- | --- | --- | --- |
| Registro de cuenta (abre sesión al registrar) | `app/accounts/api.py` | Listo | `test_accounts_api.py` |
| Inicio y cierre de sesión con cookie HttpOnly firmada | `app/accounts/` | Listo | `test_accounts_api.py`, `test_session_guard.py` |
| Límite de 5 intentos de login cada 15 min | `app/accounts/security.py` | Listo | `test_accounts_api.py` |
| Recuperar y restablecer contraseña (enlace de 15 min, un solo uso) | `app/accounts/` | Listo | `test_accounts_recovery.py` |
| API unificada (`/auth` + `/api`, un proceso y un origen) | `app/main.py` | Listo | `test_combined_api.py` |
| Chat autenticado `POST /api/chat` con selector de patrón | `app/main.py`, `app/chat/contract.py` | Listo | `test_pattern_api.py`, `test_portal.py` |
| Límite de 20 mensajes por minuto por cliente | `app/main.py` | Listo | `test_pattern_api.py` |
| Patrón Jerárquico (ventas, soporte, almacén, garantía, logística) | `app/agents/jerarquico/` | Funciona; ver pendientes | `test_hierarchical_workflows.py`, `test_multiagent_graph.py` |
| Patrón Orquestador / supervisor único | `app/agents/orquestador/` | Un supervisor encamina los roles CUSTOMER compartidos de FAQ, soporte de hardware/software, almacén, ventas, facturación, logística, garantía y reembolsos; conserva recepción, diagnóstico y cotización de servicio | contratos de paridad |
| Red descentralizada | `app/agents/decentralized/` | Los mismos roles CUSTOMER se coordinan mediante handoffs validados entre pares. El agotamiento del catálogo termina con una respuesta de inventario; las compras a proveedores quedan fuera del grafo y siguen disponibles solo para ADMIN | `tests/contract/patterns/`, `tests/integration/` |
| «Mis Tickets» del cliente `GET /api/customer/tickets` | `app/adapters/api/chat.py`, `app/database/repository.py` | Lista propia por sesión e incluye tipo y texto de diagnóstico hardware/software, cotizaciones y líneas | Contrato en `specs/007-gestion-clientes-comerciales/contracts/customer-commerce.openapi.yaml` |
| CRUD administrativo de tickets (`/api/admin/tickets`) | `app/adapters/api/admin_tickets.py`, `app/database/repository.py`, `app/accounts/session.py` | Implementado; requiere esquema completo y rol ADMIN | Guía Postman en `contexto/CRUD-tickets-admin-postman.md` |
| CRUD de inventario (`/api/inventory/parts`, `/api/inventory/categories`) | `app/adapters/api/inventory.py`, `app/application/inventory.py`, `app/adapters/persistence/inventory.py`, `app/domain/inventory.py` | Implementado; sesiones de personal ADMIN/TECHNICIAN; usa `spare_parts` y respeta referencias de presupuestos | `tests/contract/test_inventory_contract.py`, `tests/integration/test_inventory_api.py` |
| Trazas en LangSmith (contenido oculto) | `app/main.py` | Listo; se activa con `LANGSMITH_TRACING` | `test_api.py` |
| Trazas locales del Jerárquico | `app/agents/jerarquico/trace.py` | Listo | `test_hierarchical_tracing.py` |
| Correo de recuperación (SMTP u outbox local) | `app/accounts/mailer.py`, `app/email/` | Listo | `test_accounts_recovery.py` |
| Búsqueda en conocimiento (RAG) | `app/rag/`, adaptadores por patrón | Léxica compartida por defecto en los tres patrones; embeddings vectoriales optativos con `RAG_RETRIEVAL_MODE=hybrid` | `test_retriever.py`, `test_knowledge_base.py` |

| Chat autenticado por voz `POST /api/chat/audio` | `app/application/audio_chat.py`, `app/adapters/speech/`, `app/adapters/api/chat.py` | Backend implementado; desactivado por defecto | `test_audio_chat_api.py`, `test_audio_chat_patterns.py` |
| Asientos contables internos (registro, consulta, reversión y trazabilidad; solo ADMIN) | `app/adapters/api/accounting.py`, `app/adapters/persistence/accounting.py`, `sql/esquema-vacio-produccion.sql` | Implementado; tablas incluidas en el esquema de instalación | `test_accounting_api.py`, `test_accounting_contract.py`, `test_accounting_postgres.py` |
| Catálogo contable y búsqueda de cuentas (solo ADMIN) | `app/adapters/api/accounting_catalog.py`, `app/adapters/persistence/accounting_catalog.py`, migraciones `012`–`013` | Implementado; lista por plan con `q` parcial en código/denominación, filtros ACTIVE/imputable y paginación; PCGE cargado en `multiagentedb` de pruebas | Validación de lectura directa contra el repositorio: plan 1, 1,192 cuentas, 844 activas/imputables; consultas parciales `10`, `efectivo`, `caja` devuelven coincidencias |
| Exportación de informes contables (Diario, Mayor y Balance) | `app/adapters/api/accounting.py`, `app/adapters/exports/accounting_reports.py` | CSV conserva su salida actual; XLSX presenta título, periodo, filtros aplicados, tabla con encabezados legibles/filtros/filas alternas, importes S/ y resumen de totales | No hay verificación automatizada específica del formato visual del XLSX |

## Pendientes conocidos

- El backend entrega todas las categorías activas por `/api/inventory/categories`; el frontend actual todavía tiene cinco opciones fijas y debe consumir esta ruta para exponer toda la taxonomía de la base de datos.

### Patrones multiagente coherentes (Spec Kit)
- Estado de la feature 011: los tres patrones crean tickets para reparación/soporte, guardan la evaluación técnica en el ticket propio y exponen su código mientras la cotización espera confirmación. Al aceptar, guardan la cotización `REPAIR` en ese mismo ticket; el pago queda pendiente y el servicio no reserva stock. El Orquestador crea el ticket al completar la recepción, antes del diagnóstico, y conserva ese mismo ticket en la propuesta y aceptación. Ventas directas y PC_BUILD se cotizan sin ticket; aceptar revalida y reserva stock, dejando el pago pendiente. Los tres comparten políticas de rol, capacidades ADMIN, perfil efectivo de modelo y corpus RAG. Contratos, pruebas unitarias y de integración relacionadas anteriormente aprobadas: 167; contratos aislados: 124. En `multiagentedb`, las migraciones 015 y 016 figuran `RECORDED` en el ledger, verificado el 2026-11-09. Esta iteración no se probó manualmente con Groq/LangSmith ni desde el frontend; la matriz manual está en `docs/30-guia-pruebas-manuales-chat-multirole-frontend.md`.
- Chat ADMIN (2026-11-10): la API devuelve `reply` breve y `presentation` con tipo `table`, `record`, `list` o `download`; las propuestas incluyen `summary`, `values` y `presentation`. El frontend presenta tablas, campos etiquetados, listas o enlaces y no serializa `result` como texto. Contrato: `specs/011-chat-multirole-patrones/contracts/admin-chat.openapi.yaml`; guía: `docs/32-chat-admin-respuestas-estructuradas.md`. No se ejecutaron pruebas.

- Descentralizado persiste la evaluación de Hardware o Software en el ticket asociado al cliente autenticado. Si ambos especialistas actualizan el caso, se conserva el contenido de los dos campos; el `diagnosis_type` refleja el último especialista que guardó su evaluación y no se marca `HYBRID` solo por haber visitado ambos agentes. No requiere migración.

- Los tres patrones implementan nueve roles CUSTOMER: FAQ, soporte técnico de hardware, soporte de software, almacén, ventas, facturación, logística, garantía y reembolsos. No incluyen compras a proveedores; esa gestión queda en los módulos ADMIN. Jerárquico conserva sus supervisores por equipo; Orquestador usa un supervisor y Descentralizado mantiene handoffs allowlisted entre pares.

### Asientos contables internos (Spec Kit)

La API administrativa permite listar categorías, crear asientos balanceados en PEN, consultar listado/detalle y revertir un asiento mediante otro vinculado. El actor proviene de la sesión y solo `ADMIN` puede acceder. No se integra con pagos, chat, agentes ni generación PLE. Las tablas, restricciones y triggers contables están en `sql/esquema-vacio-produccion.sql`, y el plan PCGE se carga con `sql/seeds/datos-iniciales.sql`.

### Borradores incompletos del chat ADMIN

Las escrituras ADMIN reconocibles pueden comenzar con datos parciales. El backend pregunta por los campos requeridos que faltan, conserva el borrador en memoria por conversación/actor/patrón hasta cinco minutos y revalida al recibir la respuesta. Solo presenta la propuesta cuando el esquema está completo; la confirmación explícita sigue siendo necesaria para escribir. Cancelar, cambiar de operación, vencer o reiniciar el proceso descarta el borrador sin cambios de negocio. Texto y voz comparten el flujo; no requiere migración.

Las aclaraciones ADMIN también identifican errores de formato, valores enum no admitidos y referencias inexistentes antes de presentar una propuesta. El backend explica el formato/opciones aceptados, mantiene los campos válidos y vuelve a validar tras la corrección. También comprueba referencias a clientes, proveedores, repuestos, líneas, categorías y cuentas contables vigentes. Correos se validan por sintaxis; teléfonos de clientes/tickets requieren 9 dígitos peruanos y los de proveedores aceptan 7–15 dígitos internacionales. No se escribe nada mientras exista un error.

### Catálogo de cuentas contables (Spec 009)

`GET /api/admin/accounting/plans/{plan_id}/accounts` admite `q` opcional para buscar parcialmente por código o denominación (`ILIKE`), además de `status`, `postable`, `parent_id` y paginación. Sin `q`, devuelve la primera página ordenada por código. Verificación de lectura en `multiagentedb` el 2026-11-09: el plan PCGE predeterminado tiene 1,192 cuentas; 844 cumplen `ACTIVE` e imputable. Búsquedas parciales por `10`, `efectivo` y `caja` devolvieron coincidencias. No se cambió el backend en esta corrección porque la ruta y la consulta ya respondían correctamente; el frontend ahora carga una primera página automáticamente al elegir el plan y filtra por texto al escribir.

- Se conservan los tres grafos para comparación académica. El RAG común usa búsqueda léxica por defecto: manifiesto de fuentes, metadatos de confianza y procedencia, fragmentación determinista y abstención compartida. FastEmbed y Chroma quedan detrás del modo híbrido optativo y no se cargan en el flujo léxico.
- FAQ de prueba (2026-11-09): el corpus app/agents/jerarquico/knowledge_base/faq_servicio.md contiene valores provisionales; durante pruebas el asistente los comunica directamente, sin decir que son demostrativos. Reemplazar y verificar los datos antes de produccion.
- El Orquestador enruta preguntas informativas al agente FAQ y reutiliza la recuperacion y respuesta comunes con el Jerarquico; precios y stock actuales siguen consultandose desde el catalogo.
- El Descentralizado tiene un agente par `faq` al que Atención transfiere preguntas de ubicación, horarios, servicios, pagos (incluida «¿qué tipo de pagos aceptan?»), políticas y pasos para cotizar. El agente reutiliza `MarkdownFaqRetriever` y `answer_faq`; tras cerrar la respuesta, el turno siguiente vuelve a Atención para reclasificar la intención. Si falla el proveedor LLM, usa un extracto de la evidencia recuperada en lugar del mensaje genérico de error.
- La solicitud de reembolso puede registrarse como `REQUESTED` tras validar titularidad, pago completado, saldo y duplicados; la resolución sigue siendo manual y no se transfiere dinero desde el chat.
- El chat CUSTOMER consulta solo productos con stock y precio del catálogo. Si no encuentra coincidencias disponibles, lo informa, sugiere cambiar capacidad/interfaz/marca u otro artículo y termina el flujo; no deriva a compras, no crea orden ni reserva. Una solicitud explícita a proveedor indica que esa operación corresponde al módulo ADMIN.

- **Esquema de bootstrap:** `sql/creacion_tablas_ingles_sin_inserciones.sql` es legado y omite objetos actuales. `contexto/tablas postgres v2.sql` se generó desde `multiagentedb` el 2026-11-03 y elimina/recrea los objetos exportados del esquema `public`; usar solo en una BD reinicializable. Para conservar datos, aplicar migraciones. “Mis Tickets” devolvió 200 contra la BD de referencia y serializó los tickets cotizados.
- **Botón «No guardar»:** la API envía «No, rechazo el presupuesto»; el Orquestador `develop` solo reconoce «no», «rechazo», «cancelar»… La rama `alonso_orquestador` ya acepta frases que empiezan con «no, ».
- **`GROQ_MODEL`:** sin esa variable el Jerárquico no arranca y el Orquestador usa `llama-3.3-70b-versatile`, que Groq ya no reconoce. Usar `openai/gpt-oss-20b`.
- **Prueba conocida que falla:** `test_retriever.py::test_no_unrelated_documents_are_returned`.
- **Despliegue:** Render suspende la API sin tráfico (primera petición ~40 s).

## Trabajo en curso (PR y ramas)

| PR / rama | Qué cambia | Estado |
| --- | --- | --- |
| PR #31 `separar-frontend` | Quita `landing/` (el frontend pasó a TechFixAI-frontend) | Abierto; espera reconectar Vercel |
| PR #32 `feature/clean-architecture` | Capas `domain`, `application`, `adapters`, `infrastructure`; pruebas en `tests/unit`, `tests/integration`, `tests/e2e` | Abierto; en revisión |
| PR #30 (repo anterior) `frontend` | Registro con sesión + negrita en el chat | Abierto; la parte de frontend debe pasar a TechFixAI-frontend |
| Rama `patron-red-rag-aislado` | Red descentralizada con persistencia, pagos, logística y garantía | Sin PR; tiene conflictos con `develop` en `app/main.py` |
| Rama `alonso_orquestador` | Orquestador reescrito como proyecto aparte | Sin PR; no parte de `develop` actual |

PR #31 y #32 comparten un commit de documentación y se pueden fusionar en cualquier orden.

## Código duplicado

Casi no hay código copiado (un solo bloque de 8 líneas, en `decentralized/almacen.py` y `soporte.py`). Lo que sí
se repite es la misma responsabilidad implementada varias veces; antes de crear una versión nueva, usa una de estas:

| Responsabilidad | Implementaciones | Riesgo |
| --- | --- | --- |
| Configuración del entorno | `app/settings.py`, `app/accounts/config.py`, `app/config.py` | Valores por defecto distintos (p. ej. `GROQ_MODEL`) |
| Cálculo de presupuesto | `app/agents/jerarquico/tools/quotes.py`, `app/agents/orquestador/agentes/quotes.py` | Mismo caso, totales distintos según el patrón |
| Búsqueda en conocimiento | `jerarquico/retriever.py`, `orquestador/knowledge/retriever.py`, `rag/retriever.py` | Tres criterios de relevancia |
| Consulta de inventario | `decentralized/tools/almacen_tools.py`, `orquestador/tools/inventory.py`, repositorio | Reglas de stock distintas |
| Trazabilidad de stock backend | `app/adapters/persistence/inventory_movements.py`, API `/api/inventory` y migración 20261108 | CRUD admite `current_stock` obsoleto temporalmente y lo convierte en movimiento; frontend debe integrar las rutas dedicadas |
| Esquemas de diagnóstico y repuestos | `jerarquico/schemas.py` y `orquestador/graph/state.py` (`PartRequest`, `TechnicalDiagnosis`) | Campos que se separan con el tiempo |

Módulos fuera del flujo de la aplicación: `app/web.py` (interfaz Streamlit de prueba) y `app/rag/ingest.py` (script de
ingesta, se ejecuta con `python -m`); `app/agents/sales.py` y `app/tracing.py` se usan en pruebas y en el patrón de referencia.

## Evaluación de componentes RAG con Ragas

`rag_eval/evaluate_project.py` reutiliza el diagnóstico técnico jerárquico y la FAQ compartida, con 30 consultas sintéticas, referencias verificadas contra fuentes locales y métricas Faithfulness, ContextPrecision y ContextRecall. Juez JSON Schema estricto, caché y reanudación, evidencia JSON/CSV/Markdown en `.local/ragas/`. No modifica la API, el ranking ni los patrones. No equivale a evaluar el chat completo ni comparar topologías; mismo modelo genera y juzga y falta revisión humana independiente. Guía y evidencia: `docs/34-evaluacion-rag-ragas.md`; piloto inicial preservado en `evaluate_techfix.py`.
Validación del perfil Ragas 120B: 30 procesados, 25 puntuables, 3 sin contexto y 2 controles; cero errores operativos pendientes. Medias Faithfulness 0,864, Context Precision 0,960 y Context Recall 0,952 (25 casos por métrica). Backend conserva 20B; no atribuir estos resultados a ese modelo. Nueve pruebas nuevas aisladas aprobadas. Detalle y límites en docs/34-evaluacion-rag-ragas.md.

Propuesta experimental no aplicada: rag_eval/retrieval_candidate.py y compare_retrieval.py comparan preparación de consultas y selección FAQ sin modificar app/rag. En el piloto local recupera contexto y fuente esperada en 28/28 contestables; conserva 2/2 controles sin contexto. No cambia el chat ni sus puntuaciones Ragas. Evidencia y límites en docs/35-propuesta-local-recuperacion-rag.md.

Línea base actual priorizada: evaluar sin mejorar el RAG; transporte nativo del modelo 20B configurado, juez 120B, sin cambios en app/. Recuperación actual 25/28 con contexto, CP 0,960 y CR 0,952 (25 casos); fidelidad 0,990 sobre nueve respuestas técnicas, parcial por cuota diaria de 20B. No comparar como mejora con el perfil 120B. Detalle y reanudación: docs/36-linea-base-rag-existente.md.
| specs/012-cotizaciones-conceptos-libres-compras.md y docs/37-conceptos-libres-y-cotizacion-manual.md | Cambios en cotizaciones y entrada de Compras |

- Perfil de empresa usado por PLE: API /api/admin/accounting/company-profile, persistencia única company_profile, pantalla /taller/empresa; documentación en docs/38-perfil-empresa-ple.md.

| RAG híbrido | pp/rag/vectorstore.py, pp/rag/ingest.py, pp/rag/retriever.py | Backend local o Chroma Cloud; léxico por defecto; variables y proceso en docs/39-chroma-hibrido.md | tests/unit/rag/test_vectorstore_config.py

- Consulta RENIEC/SUNAT (2026-12-07): endpoint ADMIN `/api/admin/identity-lookup` consulta Decolecta desde backend; clientes guardan tipo/número de documento opcionales y dirección, proveedores reutilizan `tax_id`/`address`. Migración aditiva `019_customer_identity.sql`; no se eliminan perfiles históricos. Token por `DECOLECTA_API_TOKEN`; ver docs/39-consulta-reniec-sunat.md.

### Evaluación final y auditoría offline RAG

`rag_eval/baseline.py` incorpora generación/reanudación y puntuación separadas, métricas textuales y métricas Ragas adicionales. La corrida congelada tiene 30 casos: 25 contestables con respuesta, tres sin contexto y dos controles. El notebook ejecutado contiene la evidencia y `rag_eval/verify_baseline.py` comprueba su consistencia offline, sin generar respuestas ni volver a inferir el juez. Cobertura 25/28; CP 0,9600, CR 0,9520 y Faithfulness 0,9044 sobre 25 casos. Más métricas, denominadores y límites en [README](rag_eval/README.md) y [anexo 42](docs/42-reproduccion-determinista-rag.md).

La integración conserva el código de `develop` en `app/`, incluido el recuperador y su umbral. El experimento de umbrales permanece en `eval/rag-baseline`; no forma parte de esta integración. Documentación RAG original 37/38 renumerada a 41/42 sin cambiar las tareas del equipo.
