"""Admin routes for commercial customers; account authentication stays unchanged."""
from collections.abc import Callable
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy.exc import SQLAlchemyError

from app.accounts.session import SessionCustomer
from app.adapters.integrations.decolecta import DecolectaLookupError, lookup_identity as decolecta_lookup
from app.adapters.persistence.customers import CustomerRepositoryAdapter
from app.application.customer_profiles import CustomerConflict, CustomerNotFound, CustomerProfileService
from app.domain.contact_validation import normalize_email, split_phone_number
from app.settings import load_settings


class CustomerWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=7, max_length=10)
    phone_prefix: str = Field(default="+51", max_length=4)
    email: str | None = Field(default=None, max_length=50)
    document_type: Literal["DNI", "RUC"] | None = None
    document_number: str | None = Field(default=None, max_length=11)
    address: str | None = Field(default=None, max_length=500)

    @model_validator(mode="before")
    @classmethod
    def split_phone(cls, values):
        if isinstance(values, dict) and values.get("phone"):
            prefix, local = split_phone_number(values["phone"], minimum=9)
            values = {**values, "phone": local, "phone_prefix": prefix}
        return values

    @field_validator("display_name", "phone")
    @classmethod
    def trim_nonempty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("El campo no puede estar vacío.")
        return value

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        return normalize_email(value)

    @field_validator("phone", mode="before")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if value is None:
            return value
        local = value.strip()
        if not local.isdigit() or not 7 <= len(local) <= 10:
            raise ValueError("El teléfono debe contener entre 7 y 10 dígitos locales.")
        return local

    @field_validator("document_number", mode="before")
    @classmethod
    def normalize_document(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) and value.strip() else None

    @field_validator("address", mode="before")
    @classmethod
    def normalize_address(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) and value.strip() else None

    @model_validator(mode="after")
    def validate_document_pair(self):
        split_phone_number(f"{self.phone_prefix}{self.phone}", minimum=9)
        if (self.document_type is None) != (self.document_number is None):
            raise ValueError("El tipo y número de documento deben ingresarse juntos.")
        expected = {"DNI": 8, "RUC": 11}.get(self.document_type)
        if self.document_number is not None and (
            expected is None or len(self.document_number) != expected or not self.document_number.isdigit()
        ):
            raise ValueError("El documento debe ser DNI de 8 dígitos o RUC de 11 dígitos.")
        return self


class LinkAccount(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: int = Field(gt=0)
    identity_verified: Literal[True]


def create_customer_router(
    *, require_admin: Callable[..., SessionCustomer], repository_factory: Callable[[], Any] | None = None,
    settings_factory: Callable[[], Any] = load_settings,
    identity_lookup: Callable[[str, str], dict[str, Any]] | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/admin", tags=["clientes comerciales"])
    make_repository = repository_factory or CustomerRepositoryAdapter

    def service() -> CustomerProfileService:
        return CustomerProfileService(make_repository())

    def lookup(document_type: str, document_number: str):
        if identity_lookup is not None:
            return identity_lookup(document_type, document_number)
        token = settings_factory().decolecta_api_token
        if not token:
            raise DecolectaLookupError("not_configured", 503)
        return decolecta_lookup(document_type, document_number, token)

    @router.get("/identity-lookup")
    def lookup_document(
        response: Response,
        document_type: Literal["DNI", "RUC"] = Query(),
        document_number: str = Query(min_length=8, max_length=11),
        _admin: SessionCustomer = Depends(require_admin),
    ):
        response.headers["Cache-Control"] = "no-store"
        expected_length = 8 if document_type == "DNI" else 11
        if len(document_number) != expected_length or not document_number.isdigit():
            raise HTTPException(status_code=422, detail="Ingresa un DNI de 8 dígitos o un RUC de 11 dígitos.")
        try:
            result = lookup(document_type, document_number)
        except DecolectaLookupError as exc:
            messages = {
                "not_configured": "La consulta RENIEC/SUNAT no está configurada.",
                "document_not_found": "No se encontraron datos para ese documento.",
                "provider_timeout": "La consulta demoró demasiado. Inténtalo de nuevo.",
                "provider_rate_limited": "El servicio alcanzó su límite temporal. Inténtalo más tarde.",
                "provider_auth": "El servicio de consulta no está disponible por configuración.",
            }
            raise HTTPException(status_code=exc.status_code, detail=messages.get(
                exc.code, "No se pudo consultar RENIEC/SUNAT. Puedes completar los datos manualmente."
            )) from exc
        return result

    @router.get("/customers")
    def list_customers(
        search: str | None = Query(default=None, max_length=200),
        email: str | None = Query(default=None, min_length=5, max_length=50),
        origin: Literal["MANUAL", "PORTAL"] | None = None,
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
        _admin: SessionCustomer = Depends(require_admin),
    ):
        try:
            repository = make_repository()
            if email:
                rows = repository.list_customers(search=email.strip(), limit=2, offset=0)
                matches = [row for row in rows["items"] if (row.get("email") or "").casefold() == email.strip().casefold()]
                if not matches:
                    raise HTTPException(status_code=404, detail="No se encontró el cliente.")
                result = dict(matches[0])
                result["name"] = result["display_name"]
                return result
            rows = repository.list_customers(search=search.strip() if search else None, origin=origin, limit=limit, offset=offset)
            return {"items": rows["items"], "total": rows["total"], "limit": limit, "offset": offset}
        except HTTPException:
            raise
        except SQLAlchemyError as exc:
            raise HTTPException(status_code=503, detail="No se pudo consultar clientes.") from exc

    @router.post("/customers", status_code=201)
    def create_customer(body: CustomerWrite, admin: SessionCustomer = Depends(require_admin)):
        try:
            return service().create_manual(values=body.model_dump(), actor_id=admin.id)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except CustomerConflict as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except SQLAlchemyError as exc:
            raise HTTPException(status_code=503, detail="No se pudo registrar el cliente.") from exc

    @router.get("/customers/{customer_id}")
    def get_customer(customer_id: int = Path(gt=0), _admin: SessionCustomer = Depends(require_admin)):
        try:
            result = service().get_customer(customer_id)
        except SQLAlchemyError as exc:
            raise HTTPException(status_code=503, detail="No se pudo consultar el cliente.") from exc
        if result is None:
            raise HTTPException(status_code=404, detail="Cliente no encontrado.")
        return result

    @router.post("/customers/{customer_id}/link-account")
    def link_account(customer_id: int, body: LinkAccount, admin: SessionCustomer = Depends(require_admin)):
        try:
            return service().link_account(customer_id=customer_id, user_id=body.user_id,
                                          actor_id=admin.id, identity_verified=body.identity_verified)
        except CustomerNotFound as exc:
            raise HTTPException(status_code=404, detail="Cliente no encontrado.") from exc
        except CustomerConflict as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except SQLAlchemyError as exc:
            raise HTTPException(status_code=503, detail="No se pudo vincular la cuenta.") from exc

    return router
