# Unitarias de agentes

## Escenario

Comprueba guardas de dominio, recuperadores FAQ/conocimiento, flujos jerárquicos de ventas y devoluciones, y trazabilidad.

## Datos técnicos

Pruebas deterministas con modelos y servicios simulados; no consumen cuota de LLM.

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\agents -q
```

## Salidas

Incluidas en el resultado unitario del 2026-12-10: **332 aprobadas y 8 omitidas** en toda `tests/unit`. No se registró una corrida aislada de esta subcarpeta.
