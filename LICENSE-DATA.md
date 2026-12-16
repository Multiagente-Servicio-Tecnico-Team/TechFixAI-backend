# Licencia de los datos

El **código** de este repositorio se publica con la licencia MIT ([`LICENSE`](LICENSE)).

Los **datos** elaborados por el Equipo G10 se publican con la licencia
**Creative Commons Atribución 4.0 Internacional (CC BY 4.0)**:
<https://creativecommons.org/licenses/by/4.0/deed.es> (texto legal completo:
<https://creativecommons.org/licenses/by/4.0/legalcode.es>).

Se pueden copiar, redistribuir y adaptar con cualquier fin, incluso comercial,
siempre que se dé crédito así:

> Datos de TechFix.AI — Equipo G10, Sistema Multiagente de Servicio Técnico, Ventas y Soporte (2026), CC BY 4.0.

## Qué se considera dato

| Ruta | Contenido |
| --- | --- |
| `app/agents/jerarquico/knowledge_base/` y `data/knowledge/` | Manual de servicio, preguntas frecuentes, perfiles de armado y textos de soporte, técnico y ventas usados por los agentes |
| `data/chroma/` | Índice vectorial generado a partir de esos textos |
| `rag_eval/dataset_project.json`, `rag_eval/dataset_techfix.json` | Preguntas, referencias y casos de evaluación del RAG |
| `sql/seeds/datos-iniciales.sql` | Inventario de repuestos de referencia (precios y existencias de prueba) y categorías contables |
| `data/accounting/pcge_modificado_2019.csv` | Catálogo de cuentas contables (ver la excepción de abajo) |
| `tests/logs/` | Registros de ejecución de las pruebas |

## Fuentes de terceros

- **Plan Contable General Empresarial (PCGE) Modificado 2019:** los códigos y denominaciones
  de `data/accounting/pcge_modificado_2019.csv` y del seed provienen de la publicación del
  Ministerio de Economía y Finanzas del Perú
  (<https://www.mef.gob.pe/contenidos/conta_publ/documentac/PCGE_2019.pdf>) y conservan sus propias
  condiciones. La licencia CC BY 4.0 cubre solo lo que agregó el equipo: la clasificación
  `account_group`, `normal_balance` e `is_postable` y el formato del archivo.
- Los datos de clientes, tickets y precios son **ficticios o de prueba**; no corresponden a
  personas ni a operaciones reales.

Los datos se entregan «tal cual», sin garantías, igual que el código.
