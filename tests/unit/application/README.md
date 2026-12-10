# Unitarias de aplicación

## Escenario

Valida casos de uso de contabilidad, chat, audio, ventas/cotizaciones, inventario, sesiones, tickets, devoluciones y logística.

## Datos técnicos

Puertos y repositorios simulados; incluye capacidades del chat ADMIN y validaciones previas a persistencia.

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\application -q
```

## Salidas

Incluidas en el resultado unitario del 2026-12-10: **332 aprobadas y 8 omitidas** en toda `tests/unit`. No se registró una corrida aislada de esta subcarpeta.
