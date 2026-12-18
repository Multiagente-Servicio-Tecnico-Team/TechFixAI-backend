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

Corrida del 2026-12-16 (suite completa, conteo de esta subcarpeta): **30 aprobadas y 6 omitidas**.
