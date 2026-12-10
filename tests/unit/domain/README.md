# Unitarias de dominio

## Escenario

Comprueba entidades y reglas puras de contabilidad, perfiles de cliente, inventario, órdenes de compra y errores de capacidades.

## Datos técnicos

Pruebas aisladas de dominio; importes y cantidades se validan sin acceso a infraestructura.

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\domain -q
```

## Salidas

Incluidas en el resultado unitario del 2026-12-10: **332 aprobadas y 8 omitidas** en toda `tests/unit`. No se registró una corrida aislada de esta subcarpeta.
