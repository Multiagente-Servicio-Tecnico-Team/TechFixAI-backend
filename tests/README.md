# Pruebas del backend

Guía de escenarios, datos técnicos y resultados de las pruebas del backend. La configuración de `pytest.ini` ejecuta unitarias, integración y contrato; las pruebas heredadas y E2E se lanzan aparte.

## Guías por carpeta

- [Unitarias](unit/README.md), con guías por subcategoría: [accounts](unit/accounts/README.md), [adapters](unit/adapters/README.md), [agents](unit/agents/README.md), [application](unit/application/README.md), [architecture](unit/architecture/README.md), [domain](unit/domain/README.md), [infrastructure](unit/infrastructure/README.md) y [rag](unit/rag/README.md).
- [Integración](integration/README.md).
- [Contratos](contract/README.md) y [contratos de patrones](contract/patterns/README.md).
- [E2E y herramientas manuales](e2e/README.md).
- [Fixtures compartidas](fixtures/README.md).

## Escenarios cubiertos

| Tipo | Escenarios principales | Datos técnicos |
| --- | --- | --- |
| Unitarias (`tests/unit`) | Reglas de dominio, casos de uso, validaciones, permisos, límites, contratos de esquema/migraciones, RAG y configuración. | Pytest; dobles/mocks para aislar red, BD y proveedores externos. |
| Integración (`tests/integration`) | Rutas FastAPI, autenticación/autorización, clientes y proveedores, tickets, ventas, compras, contabilidad, chat y persistencia simulada. | `TestClient`/HTTPX y SQLite o repositorios de prueba; sin PostgreSQL de producción, SMTP ni llamadas a modelos. |
| Contrato (`tests/contract`) | Formas de request/response y compatibilidad de los contratos HTTP, incluido el chat. | Pytest y esquemas Pydantic/OpenAPI; ejecución separada porque no está en `pytest.ini`. |
| Heredadas en raíz (`tests/test_*.py`) | Flujos de compras, locks/ownership, contexto financiero, checkpoints de pago, PLE y software. | Excluidas por `testpaths`; revisar cada fixture antes de ejecutar. `test_compras_e2e.py` importa una fixture del árbol `legacy`. |
| E2E y manuales (`tests/e2e`) | Grafo multiagente, consulta de BD, envío de correo y recorridos en navegador/portal. | Pueden requerir servicios, claves o datos externos. `test_database.py` conecta al `engine`; `test_email.py` envía correo a `TEST_EMAIL_TO`; scripts de navegador/portal son manuales. |

## Comandos

Desde la raíz de este repositorio en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit -q
.\.venv\Scripts\python.exe -m pytest tests\integration -q
.\.venv\Scripts\python.exe -m pytest tests\contract -q
.\.venv\Scripts\python.exe -m pytest -q
```

Para los E2E, ejecutar cada prueba explícitamente solo con una BD descartable, credenciales de prueba y destinatario controlado. No usar el `.env` de producción. Los scripts `serve_portal.py`, `record_examples.py` y `browser.cjs` no son pruebas automáticas de CI.

La prueba de interfaz heredada `tests/decentralized_quote_frontend.test.jsx` requiere Vitest/Vite instalados en `landing/node_modules`; esa carpeta no tiene actualmente esos ejecutables. No forma parte de la suite del frontend activo (`TechFixAI-frontend`).

## Salidas verificadas

Última ejecución local: **2026-12-16** (develop `cf67bd1`, con la comparación de arquitecturas del PR #53).

| Comando | Resultado |
| --- | --- |
| `tests/unit` | 352 pruebas: 346 aprobadas, 6 omitidas (más 2 módulos omitidos por dependencias opcionales). |
| `tests/integration` | 282 pruebas: 273 aprobadas, 5 omitidas, **4 fallidas** (ver abajo). |
| `tests/contract` | 125 aprobadas. |
| `python -m pytest -q` (suite predeterminada) | 761 pruebas: 744 aprobadas, 13 omitidas, 4 fallidas, 1 warning en 26 s. |

**Las 4 fallidas no están aisladas.** Son de `tests/integration/test_pattern_api.py`
(`test_selector_lists_patterns_and_chat_runs_selected_graph`, `test_decentralized_api_reuses_conversation_thread_for_followup`,
`test_hierarchical_quote_save_and_pattern_lock` y `test_orchestrator_quote_preview_maps_to_frontend_contract`) y resuelven el
perfil del cliente contra el PostgreSQL real del `.env`:

- con PostgreSQL apagado fallan por conexión rechazada (`localhost:5432`);
- con PostgreSQL encendido fallan con «La sesión no corresponde a una cuenta CUSTOMER activa», porque la cuenta se
  crea en la base SQLite de la prueba y no existe en PostgreSQL.

Pasan solo si la base local tiene esa misma cuenta, así que su resultado depende del equipo. Se corrigen
inyectando el repositorio de perfiles de cliente en la fixture, no en la aplicación.
| Regresión raíz seleccionada (locks, owners, PLE, software) | 33 aprobadas y 81 errores de setup: el test heredado de software referencia `app/agents/decentralized/software.py`, que ya no existe. |
| Regresión raíz ampliada (incluía durable ownership, contexto financiero y checkpoint de pago) | Detenida durante colección: faltan imports de fixture `test_checkpoint_api_lifespan` y `test_software_e2e` en el `pythonpath` de esta configuración. |

En la revisión del 2026-12-10 se corrigieron `test_accounts_api.py` y `test_supplier_detail_api.py`, que pasan; de `test_pattern_api.py` siguen dependiendo de PostgreSQL las 4 pruebas indicadas arriba. Los tests de raíz con setup roto son legado fuera de `testpaths`; no deben confundirse con el resultado verde de `unit`, `integration` y `contract`. Los tests que precisan servicios reales y la prueba de interfaz heredada no se ejecutaron; por eso no se reporta una salida de éxito para esos grupos.

## Convenciones y alcance

- `pytest.ini` es la suite aislada predeterminada: `python -m pytest -q` ejecuta unitarias, integración y contrato.
- Usa `--basetemp` distinto para ejecuciones paralelas o consecutivas si Windows mantiene bloqueados directorios temporales.
- Las omisiones corresponden a pruebas condicionales por dependencias/configuración no presente; revisa el resumen de Pytest para el motivo de cada una.
- Antes de añadir una prueba que use red, SMTP, PostgreSQL, navegador o LLM, deja claro qué recurso externo usa y cómo aislarlo.
