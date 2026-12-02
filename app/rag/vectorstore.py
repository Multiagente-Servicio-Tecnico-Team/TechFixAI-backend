"""Construcción diferida del vectorstore local o de Chroma Cloud."""
from pathlib import Path

from app.rag.constants import COLLECTION_NAME, CORPUS_VERSION, EMBEDDING_MODEL
from app.settings import load_settings


def create_vectorstore(*, create_collection: bool):
    """Create a Chroma adapter without loading it in lexical-only processes."""
    settings = load_settings()
    kwargs = {
        "collection_name": COLLECTION_NAME,
        "collection_metadata": {
            "corpus_version": CORPUS_VERSION,
            "embedding_model": EMBEDDING_MODEL,
        },
        "create_collection_if_not_exists": create_collection,
    }

    if settings.rag_vector_backend == "cloud":
        if not settings.chroma_cloud_api_key or not settings.chroma_tenant or not settings.chroma_database:
            raise RuntimeError(
                "Configura CHROMA_API_KEY, CHROMA_TENANT y CHROMA_DATABASE para usar Chroma Cloud."
            )
        kwargs.update(
            chroma_cloud_api_key=settings.chroma_cloud_api_key,
            tenant=settings.chroma_tenant,
            database=settings.chroma_database,
            collection_configuration={"spann": {"space": "cosine"}},
        )
    else:
        base_dir = Path(__file__).resolve().parents[2]
        persist_directory = settings.chroma_persist_directory or str(base_dir / "data" / "chroma")
        kwargs["persist_directory"] = str(persist_directory)
        kwargs["collection_configuration"] = {"hnsw": {"space": "cosine"}}

    from langchain_chroma import Chroma

    from app.rag.embeddings import create_embeddings

    kwargs["embedding_function"] = create_embeddings()
    return Chroma(**kwargs)
