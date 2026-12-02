# Cotizaciones con conceptos libres y simplificación de Compras

## Objetivo

Permitir que el personal emita cotizaciones de servicio o venta con repuestos del catálogo y conceptos libres. La mano de obra de una cotización de ticket se captura por operación. La pantalla Compras empieza por las órdenes y proveedores; los comprobantes de proveedor dejan de formar parte del flujo visible principal.

## Reglas

- Mano de obra editable por cotización, persistida en `quotes.labor_cost`.
- Líneas de catálogo conservan `spare_part_id`; líneas libres guardan `custom_item_name`, cantidad, precio unitario y subtotal en `quote_details`.
- El backend calcula subtotales y total. Los conceptos libres de venta no se reservan ni descuentan del inventario; al confirmarse el cobro sí se copian como líneas históricas de la venta.
- Compras conserva órdenes, recepción física y proveedores. El detalle incluye un espacio vacío para el PDF; no se carga archivo todavía.
- Sin migración: los campos actuales de `quote_details`, `quotes.labor_cost` y `sales_order_items` cubren este alcance. El futuro adjunto PDF sí requerirá diseñar almacenamiento y metadatos.

## Verificación

Se hizo revisión estática de los cambios y contratos. No se ejecutaron pruebas automatizadas ni se usaron datos de base de datos.
