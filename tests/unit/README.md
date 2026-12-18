# Pruebas unitarias

## Escenario

Verifica reglas de dominio, casos de uso, adaptadores aislados, arquitectura, infraestructura, configuración, RAG y limpieza de datos de prueba sin levantar servicios externos.

## Datos técnicos

Pytest con fixtures y dobles locales. Esta carpeta contiene pruebas generales y subcategorías `accounts`, `adapters`, `agents`, `application`, `architecture`, `domain`, `infrastructure` y `rag`.

Guías de subcategorías: [accounts](accounts/README.md), [adapters](adapters/README.md), [agents](agents/README.md), [application](application/README.md), [architecture](architecture/README.md), [domain](domain/README.md), [infrastructure](infrastructure/README.md) y [rag](rag/README.md).

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit -q
```

## Salidas

Verificado el 2026-12-16: **346 aprobadas y 6 omitidas** (352 pruebas), más 2 módulos omitidos por dependencias opcionales. Cada README hijo indica el conteo de su subcarpeta y su comando de aislamiento.
