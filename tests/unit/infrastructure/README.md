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

Corrida del 2026-12-16 (suite completa, conteo de esta subcarpeta): **21 aprobadas**.
