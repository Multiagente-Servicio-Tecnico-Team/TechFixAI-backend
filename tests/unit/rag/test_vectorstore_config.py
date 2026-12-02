from types import ModuleType, SimpleNamespace
import sys

import pytest

import app.rag.vectorstore as vectorstore


def _capture_chroma(monkeypatch):
    captured = {}

    class FakeChroma:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    chroma_module = ModuleType("langchain_chroma")
    chroma_module.Chroma = FakeChroma
    monkeypatch.setitem(sys.modules, "langchain_chroma", chroma_module)
    import app.rag.embeddings as embeddings
    monkeypatch.setattr(embeddings, "create_embeddings", lambda: "fake-embeddings")
    return captured


def test_local_vectorstore_uses_configured_persistent_path(monkeypatch):
    captured = _capture_chroma(monkeypatch)
    persist_path = "C:/test/chroma-index"
    monkeypatch.setattr(
        vectorstore,
        "load_settings",
        lambda: SimpleNamespace(rag_vector_backend="local", chroma_persist_directory=persist_path),
    )

    vectorstore.create_vectorstore(create_collection=False)

    assert captured["persist_directory"] == persist_path
    assert captured["create_collection_if_not_exists"] is False
    assert captured["collection_configuration"] == {"hnsw": {"space": "cosine"}}
    assert "chroma_cloud_api_key" not in captured


def test_cloud_vectorstore_uses_server_credentials_without_local_disk(monkeypatch):
    captured = _capture_chroma(monkeypatch)
    monkeypatch.setattr(
        vectorstore,
        "load_settings",
        lambda: SimpleNamespace(
            rag_vector_backend="cloud",
            chroma_cloud_api_key="test-secret",
            chroma_tenant="tenant-id",
            chroma_database="knowledge",
        ),
    )

    vectorstore.create_vectorstore(create_collection=True)

    assert captured["chroma_cloud_api_key"] == "test-secret"
    assert captured["tenant"] == "tenant-id"
    assert captured["database"] == "knowledge"
    assert captured["create_collection_if_not_exists"] is True
    assert captured["collection_configuration"] == {"spann": {"space": "cosine"}}
    assert "persist_directory" not in captured


def test_cloud_vectorstore_rejects_missing_credentials(monkeypatch):
    monkeypatch.setattr(
        vectorstore,
        "load_settings",
        lambda: SimpleNamespace(
            rag_vector_backend="cloud",
            chroma_cloud_api_key=None,
            chroma_tenant="tenant-id",
            chroma_database="knowledge",
        ),
    )

    with pytest.raises(RuntimeError, match="CHROMA_API_KEY"):
        vectorstore.create_vectorstore(create_collection=False)
