# Unitarias de adaptadores

## Escenario

Verifica repositorios y adaptadores para contabilidad, inventario, devoluciones, Decolecta, transcripción y trazas, incluidas comprobaciones de privacidad.

## Datos técnicos

Pruebas unitarias con dependencias externas simuladas; no hacen llamadas reales a RENIEC/SUNAT, Groq ni PostgreSQL.

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\adapters -q
```

## Salidas

Incluidas en el resultado unitario del 2026-12-10: **332 aprobadas y 8 omitidas** en toda `tests/unit`. No se registró una corrida aislada de esta subcarpeta.
