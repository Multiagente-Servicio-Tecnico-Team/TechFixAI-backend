# Pruebas de integración

## Escenario

Comprueba en conjunto endpoints y componentes de cuentas, chat, tickets, portal, inventario, compras, ventas, contabilidad, proveedores y trazabilidad.

## Datos técnicos

FastAPI TestClient/HTTPX, fixtures compartidas, repositorios de prueba y SQLite cuando corresponde. Las pruebas que explícitamente requieren PostgreSQL están condicionadas; no se usa la BD productiva.

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\integration -q
```

## Salidas

Verificado el 2026-12-10: **277 aprobadas y 5 omitidas**. Los casos de cuentas, proveedor y patrones se ajustaron al contrato vigente de prefijo telefónico, esquema SQLite y `create_app`; corrida focalizada: 38 aprobadas.
