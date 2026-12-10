"""Commercial customer profile validation, independent of authentication storage."""
from dataclasses import dataclass
from typing import Mapping

from app.domain.customer_commerce import CustomerOrigin
from app.domain.contact_validation import split_phone_number


@dataclass(frozen=True)
class CustomerProfileDraft:
    display_name: str
    phone: str
    phone_prefix: str
    email: str | None
    origin: CustomerOrigin
    user_id: int | None = None
    document_type: str | None = None
    document_number: str | None = None
    address: str | None = None


def validate_customer_profile(
    values: Mapping[str, object], *, origin: str, user_id: int | None = None
) -> CustomerProfileDraft:
    try:
        normalized_origin = CustomerOrigin(origin)
    except ValueError as exc:
        raise ValueError("El origen debe ser MANUAL o PORTAL.") from exc

    name_value = values.get("display_name")
    display_name = name_value.strip() if isinstance(name_value, str) else ""
    if not 2 <= len(display_name) <= 100:
        raise ValueError("El nombre debe tener entre 2 y 100 caracteres.")

    phone_value = values.get("phone")
    phone = phone_value.strip() if isinstance(phone_value, str) else ""
    phone_prefix_value = values.get("phone_prefix")
    phone_prefix = phone_prefix_value.strip() if isinstance(phone_prefix_value, str) else "+51"
    phone_prefix, phone = split_phone_number(phone if phone.startswith("+") else f"{phone_prefix}{phone}", minimum=9)

    email_value = values.get("email")
    email: str | None = None
    if email_value is not None:
        if not isinstance(email_value, str):
            raise ValueError("El correo debe ser texto o null.")
        email = email_value.strip().casefold()
        if len(email) > 50 or not email or "@" not in email or "." not in email.rsplit("@", 1)[-1]:
            raise ValueError("El correo no es válido.")

    if user_id is not None and (isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0):
        raise ValueError("La cuenta vinculada no es válida.")
    raw_type = values.get("document_type")
    raw_number = values.get("document_number")
    document_type = raw_type.strip().upper() if isinstance(raw_type, str) and raw_type.strip() else None
    document_number = raw_number.strip() if isinstance(raw_number, str) and raw_number.strip() else None
    if (document_type is None) != (document_number is None):
        raise ValueError("El tipo y número de documento deben ingresarse juntos.")
    if document_type is not None:
        expected_length = {"DNI": 8, "RUC": 11}.get(document_type)
        if expected_length is None or not document_number.isdigit() or len(document_number) != expected_length:
            raise ValueError("El documento debe ser DNI de 8 dígitos o RUC de 11 dígitos.")
    raw_address = values.get("address")
    address = raw_address.strip() if isinstance(raw_address, str) and raw_address.strip() else None
    if address is not None and len(address) > 500:
        raise ValueError("La dirección no debe superar los 500 caracteres.")
    if normalized_origin is CustomerOrigin.PORTAL and user_id is None:
        raise ValueError("Un perfil PORTAL requiere una cuenta autenticada.")
    return CustomerProfileDraft(display_name, phone, phone_prefix, email, normalized_origin, user_id,
                                document_type, document_number, address)
