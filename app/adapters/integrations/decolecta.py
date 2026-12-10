"""Cliente servidor para las consultas RENIEC/SUNAT de Decolecta."""
from __future__ import annotations

from typing import Any

import httpx


class DecolectaLookupError(Exception):
    def __init__(self, code: str, status_code: int = 502):
        self.code = code
        self.status_code = status_code
        super().__init__(code)


def lookup_identity(document_type: str, document_number: str, api_token: str) -> dict[str, Any]:
    if not api_token:
        raise DecolectaLookupError("not_configured", 503)
    if document_type == "DNI":
        endpoint = "https://api.decolecta.com/v1/reniec/dni"
    elif document_type == "RUC":
        endpoint = "https://api.decolecta.com/v1/sunat/ruc"
    else:
        raise DecolectaLookupError("invalid_document", 422)

    try:
        response = httpx.get(
            endpoint,
            params={"numero": document_number},
            headers={"Authorization": f"Bearer {api_token}", "Accept": "application/json"},
            timeout=8.0,
        )
    except httpx.TimeoutException as exc:
        raise DecolectaLookupError("provider_timeout", 504) from exc
    except httpx.HTTPError as exc:
        raise DecolectaLookupError("provider_unavailable", 502) from exc

    if response.status_code in {400, 404, 422}:
        raise DecolectaLookupError("document_not_found", 404)
    if response.status_code in {401, 403}:
        raise DecolectaLookupError("provider_auth", 503)
    if response.status_code == 429:
        raise DecolectaLookupError("provider_rate_limited", 503)
    if response.is_error:
        raise DecolectaLookupError("provider_unavailable", 502)
    try:
        data = response.json()
    except ValueError as exc:
        raise DecolectaLookupError("provider_invalid_response", 502) from exc
    if not isinstance(data, dict):
        raise DecolectaLookupError("provider_invalid_response", 502)

    if document_type == "DNI":
        first_name = str(data.get("first_name") or "").strip()
        first_last_name = str(data.get("first_last_name") or "").strip()
        second_last_name = str(data.get("second_last_name") or "").strip()
        display_name = str(data.get("full_name") or " ".join(
            value for value in (first_last_name, second_last_name, first_name) if value
        )).strip()
        result = {
            "document_type": "DNI",
            "document_number": str(data.get("document_number") or document_number),
            "display_name": display_name,
            "first_name": first_name,
            "first_last_name": first_last_name,
            "second_last_name": second_last_name,
            "address": None,
            "status": None,
            "condition": None,
        }
    else:
        result = {
            "document_type": "RUC",
            "document_number": str(data.get("numero_documento") or document_number),
            "display_name": str(data.get("razon_social") or "").strip(),
            "first_name": None,
            "first_last_name": None,
            "second_last_name": None,
            "address": str(data.get("direccion") or data.get("dirección") or "").strip() or None,
            "status": str(data.get("estado") or "").strip() or None,
            "condition": str(data.get("condicion") or "").strip() or None,
        }
    if not result["display_name"] or result["document_number"] != document_number:
        raise DecolectaLookupError("provider_invalid_response", 502)
    return result
