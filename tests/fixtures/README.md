# Fixtures compartidas

## Escenario

Proporciona datos y constructores reutilizables para pruebas de ventas/comercio con clientes.

## Datos técnicos

`customer_commerce.py` contiene utilidades de datos de prueba importadas por otras suites; no es una suite de casos ejecutable por sí sola.

## Ejecución

Ejecutar una prueba que use esta fixture, por ejemplo:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit tests\integration -q
```

## Salidas

No aplica una salida aislada a esta carpeta. Sus fixtures quedan verificadas indirectamente por los tests que las importan; la suite predeterminada del 2026-12-16 ejecutó **761 pruebas: 744 aprobadas, 13 omitidas y 4 fallidas** (ver [`tests/README.md`](../README.md)).
