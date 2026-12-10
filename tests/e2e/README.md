# Pruebas end-to-end y herramientas manuales

## Escenario

Incluye el recorrido del grafo multiagente y herramientas para consultar BD, servir el portal, grabar ejemplos y automatizar navegador.

## Datos técnicos

`test_database.py` accede al `engine`; `test_email.py` manda correo al destinatario de `TEST_EMAIL_TO`; `test_e2e_decentralized.py` invoca el grafo y depende de fixtures/configuración de agentes. Los scripts `serve_portal.py`, `record_examples.py` y `browser.cjs` son herramientas manuales.

## Ejecución

```powershell
.\.venv\Scripts\python.exe -m pytest tests\e2e -q
```

Ejecutar únicamente con BD descartable, credenciales de prueba y correo destinatario controlado. Revisar cada script antes de usarlo; no apuntar al `.env` productivo.

## Salidas

No ejecutadas en la revisión del 2026-12-10 porque pueden usar servicios reales. No hay resultado de aprobación registrado para esta carpeta.
