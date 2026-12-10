# Pruebas de contrato

## Escenario

Verifica compatibilidad de contratos HTTP de ventas, tickets, clientes, inventario, contabilidad y chat, incluyendo equivalencia entre patrones de chat.

## Datos técnicos

Pytest, modelos/esquemas Pydantic y fixtures; no requiere servicios externos.

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\contract -q
```

## Salidas

Verificado el 2026-12-10: **125 aprobadas**. El directorio `patterns` agrupa contratos específicos de los patrones de chat.
