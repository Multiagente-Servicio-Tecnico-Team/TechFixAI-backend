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

Corrida del 2026-12-16 (suite completa, conteo de esta subcarpeta): **36 aprobadas**.
