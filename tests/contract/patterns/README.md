# Contratos de patrones de chat

## Escenario

Comprueba paridad entre patrones para chat ADMIN/cliente, audio, catálogo, conocimiento, cotizaciones, flujo de servicio, trazabilidad y argumentos de herramientas no confiables.

## Datos técnicos

Fixtures y escenarios compartidos en `conftest.py` y `scenarios.py`; aserciones de contrato sobre respuesta y estado, sin llamadas reales a modelos.

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\contract\patterns -q
```

## Salidas

Incluidas en la corrida de contratos del 2026-12-10: **125 aprobadas** en todo `tests/contract`. No se guardó un conteo aislado para esta carpeta.
