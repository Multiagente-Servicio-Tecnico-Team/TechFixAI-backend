import httpx
import pytest

from app.adapters.integrations.decolecta import DecolectaLookupError, lookup_identity


def test_lookup_dni_maps_reniec_fields(monkeypatch):
    def fake_get(url, **kwargs):
        assert url.endswith("/v1/reniec/dni")
        assert kwargs["params"] == {"numero": "46027897"}
        assert kwargs["headers"]["Authorization"] == "Bearer secret"
        return httpx.Response(200, json={
            "first_name": "ROXANA KARINA", "first_last_name": "DELGADO",
            "second_last_name": "HUAMANI", "full_name": "DELGADO HUAMANI ROXANA KARINA",
            "document_number": "46027897",
        })

    monkeypatch.setattr(httpx, "get", fake_get)
    result = lookup_identity("DNI", "46027897", "secret")
    assert result["display_name"] == "DELGADO HUAMANI ROXANA KARINA"
    assert result["address"] is None


def test_lookup_ruc_maps_legal_name_address_and_sunat_status(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *_args, **_kwargs: httpx.Response(200, json={
        "razon_social": "REXTIE S.A.C.", "numero_documento": "20601030013",
        "direccion": "AV. EJEMPLO 123", "estado": "ACTIVO", "condicion": "HABIDO",
    }))
    result = lookup_identity("RUC", "20601030013", "secret")
    assert result["display_name"] == "REXTIE S.A.C."
    assert result["address"] == "AV. EJEMPLO 123"
    assert result["status"] == "ACTIVO"
    assert result["condition"] == "HABIDO"


@pytest.mark.parametrize("status", [400, 404, 422])
def test_lookup_maps_invalid_document(status, monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *_args, **_kwargs: httpx.Response(status))
    with pytest.raises(DecolectaLookupError) as error:
        lookup_identity("DNI", "46027897", "secret")
    assert error.value.code == "document_not_found"
    assert error.value.status_code == 404


def test_lookup_rejects_mismatched_provider_document(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *_args, **_kwargs: httpx.Response(200, json={
        "first_name": "ROXANA", "document_number": "00000000",
    }))
    with pytest.raises(DecolectaLookupError, match="provider_invalid_response"):
        lookup_identity("DNI", "46027897", "secret")
