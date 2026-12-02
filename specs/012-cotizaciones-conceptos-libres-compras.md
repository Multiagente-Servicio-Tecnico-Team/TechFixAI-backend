# 012 — Cotizaciones con conceptos libres y Compras centrada en órdenes

La interfaz permite cotizar repuestos de inventario o conceptos libres en tickets y ventas. En tickets, ADMIN captura también la mano de obra. Los conceptos libres requieren descripción, cantidad y precio unitario; el backend calcula subtotales y total.

La compra visible se inicia con órdenes de compra. Proveedores y recepción permanecen disponibles. El detalle reserva un espacio vacío para el futuro PDF de la orden emitida, sin carga en este alcance. Las pantallas de comprobantes dejan de ser la entrada del módulo, pero sus tablas y API se conservan para no perder historial.

El esquema existente es suficiente para las líneas libres y el precio de mano de obra. No se requiere migración. La carga futura de PDF necesita un diseño separado de almacenamiento y metadatos.
