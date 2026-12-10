# Unitarias de RAG

## Escenario

Comprueba ingesta, configuración de vectorstore, candidatos, recuperador compartido y evaluación RAG.

## Datos técnicos

Los tests de unidad usan proveedores y almacenamiento simulados/locales; no ejecutan evaluaciones con LLM ni cargan un índice de producción.

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\rag -q
```

## Salidas

Incluidas en el resultado unitario del 2026-12-10: **332 aprobadas y 8 omitidas** en toda `tests/unit`. No se registró una corrida aislada de esta subcarpeta.
