# Consulta RENIEC y SUNAT para formularios

## Flujo

- ADMIN consulta `GET /api/admin/identity-lookup?document_type=DNI|RUC&document_number=...`.
- El backend usa `DECOLECTA_API_TOKEN` en el encabezado Bearer y consulta RENIEC DNI o SUNAT RUC básico. La clave no llega al navegador ni se incluye en la URL.
- DNI completa nombre y apellidos. RUC completa razón social y dirección; muestra estado y condición para revisión. Teléfono y correo siguen siendo manuales.
- Si falta configuración, el documento no existe o el proveedor falla, el formulario permite ingresar los datos manualmente.
- El endpoint requiere ADMIN y devuelve `Cache-Control: no-store`.

## Persistencia

La migración aditiva `sql/migrations/019_customer_identity.sql` agrega documento opcional y dirección a `public.customers`, valida DNI (8 dígitos)/RUC (11 dígitos) y evita duplicados por tipo y número. Los clientes existentes permanecen sin documento; no se borran registros ni relaciones.

Los proveedores ya guardan `tax_id`, razón social y dirección. El formulario consulta SUNAT usando su RUC y completa esos campos; no requiere columnas nuevas. Compras conserva los snapshots actuales del proveedor.

## Configuración

Agregar `DECOLECTA_API_TOKEN` al entorno local del backend y al servicio backend en Render. Nunca agregar el token al `.env` del frontend. La migración debe aplicarse una sola vez al PostgreSQL destino después de verificar que el despliegue usa el esquema `public.customers` previsto.

## Referencias

- [Documentación de integración SUNAT/RUC de Decolecta](https://decolecta.gitbook.io/docs/servicios/integrations)
- [Documentación de integración RENIEC/DNI de Decolecta](https://decolecta.gitbook.io/docs/servicios/integrations-2)
