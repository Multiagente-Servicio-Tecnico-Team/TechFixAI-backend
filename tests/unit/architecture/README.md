# Unitarias de arquitectura

## Escenario

Comprueba reglas de dependencias entre capas y consistencia de patrones e inventario.

## Datos técnicos

Análisis estático/imports del código en pruebas Pytest; no requiere API ni BD.

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\architecture -q
```

## Salidas

Incluidas en el resultado unitario del 2026-12-10: **332 aprobadas y 8 omitidas** en toda `tests/unit`. No se registró una corrida aislada de esta subcarpeta.
