# Unitarias de infraestructura

## Escenario

Verifica límites de solicitudes, settings, contratos de esquema, scripts SQL y requisitos de persistencia.

## Datos técnicos

Inspección/configuración local; no aplica migraciones a una BD real ni requiere PostgreSQL.

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\infrastructure -q
```

## Salidas

Incluidas en el resultado unitario del 2026-12-10: **332 aprobadas y 8 omitidas** en toda `tests/unit`. No se registró una corrida aislada de esta subcarpeta.
