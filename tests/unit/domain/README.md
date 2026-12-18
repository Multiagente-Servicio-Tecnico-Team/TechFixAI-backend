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

Corrida del 2026-12-16 (suite completa, conteo de esta subcarpeta): **73 aprobadas**.
