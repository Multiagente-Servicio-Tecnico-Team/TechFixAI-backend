# Perfil de empresa para PLE

El ADMIN configura la razón social y el RUC desde el menú de usuario en `/taller/empresa`. La API `GET/PUT /api/admin/accounting/company-profile` persiste una sola fila en `company_profile`; no se registra historial de cambios del RUC.

La validación y descarga de Libro Diario PLE usan el RUC persistido para validar los 11 dígitos y construir el nombre de archivo. Si el perfil todavía no está configurado, la exportación queda invalidada con un mensaje que dirige al ADMIN a la configuración. La interfaz de contabilidad muestra el RUC activo y enlaza a su edición.

El cambio de esquema se entrega en `sql/migrations/018_company_profile.sql` y se incorpora al esquema para bases nuevas. En `multiagentedb` local se aplicó el SQL aditivo, se confirmó la tabla y se registró la versión 018. No se modificaron datos contables ni se cargó un RUC inicial.

La exportación sigue siendo una herramienta interna. Configurar razón social y RUC no certifica que el libro cumpla las obligaciones tributarias de una empresa.
