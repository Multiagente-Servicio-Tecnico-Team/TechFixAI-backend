# Unitarias de adaptadores

## Escenario

Verifica repositorios y adaptadores para contabilidad, inventario, devoluciones, Decolecta, transcripción y trazas, incluidas comprobaciones de privacidad, y la comparación en vivo de arquitecturas (`test_compare_patterns.py`: eventos SSE, aislamiento de fallos, tiempo límite, cancelación, modo sin escritura y acceso solo ADMIN).

## Datos técnicos

Pruebas unitarias con dependencias externas simuladas; no hacen llamadas reales a RENIEC/SUNAT, Groq ni PostgreSQL.

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\adapters -q
```

## Salidas

Corrida del 2026-12-16 (suite completa, conteo de esta subcarpeta): **80 aprobadas**.
