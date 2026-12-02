# Chroma híbrido: modo local y Chroma Cloud

El runtime conserva `RAG_RETRIEVAL_MODE=lexical` por defecto. Para activar búsqueda híbrida, usa `RAG_RETRIEVAL_MODE=hybrid`; `RAG_VECTOR_BACKEND=local` abre la colección en `data/chroma` (o `CHROMA_PERSIST_DIRECTORY`) y `RAG_VECTOR_BACKEND=cloud` conecta a Chroma Cloud con API key, tenant y database.

La colección actual se identifica por `servicio_tecnico_v3` y usa distancia coseno para generar puntuaciones compatibles con los umbrales del recuperador. La colección `v2` se conserva como respaldo y no se consulta. Ejecuta `python -m app.rag.ingest` después de seleccionar el backend para crear/sincronizar sus fragmentos. Los IDs son deterministas, el reingreso elimina solo IDs obsoletos de la colección versionada actual y deja colecciones antiguas intactas. La búsqueda de la aplicación nunca crea colecciones; si la colección o el servicio no están disponibles, registra el tipo de fallo y continúa con búsqueda léxica.

Para Cloud, configura `RAG_VECTOR_BACKEND=cloud`, `RAG_RETRIEVAL_MODE=hybrid`, `CHROMA_API_KEY`, `CHROMA_TENANT` y `CHROMA_DATABASE` en el entorno del backend. Ejecuta la ingesta una vez desde un entorno autorizado que tenga esas variables. El modelo FastEmbed sigue produciendo los embeddings en el backend; Chroma Cloud almacena y busca los vectores. La sincronización y las consultas deben usar el mismo modelo de embeddings.

En Render, el modo local requiere un disco persistente montado y `CHROMA_PERSIST_DIRECTORY` apuntando a ese montaje. En el plan gratuito, el sistema de archivos local es efímero. Cloud evita mantener el índice en ese disco, pero las credenciales y la conectividad externa son necesarias.
