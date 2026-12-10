"""Normalización y validación compartida de datos de contacto."""
import re


_EMAIL = re.compile(
    r"^[A-Z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Z0-9!#$%&'*+/=?^_`{|}~-]+)*@"
    r"(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+(?:[A-Z]{2,63}|XN--[A-Z0-9-]{2,59})$",
    re.IGNORECASE,
)
_LOCAL_PHONE_CHARS = re.compile(r"^\+?[0-9().\s-]+$")
PHONE_LENGTHS = {"+51": (9, 9), "+56": (9, 9), "+57": (10, 10), "+52": (10, 10)}


def split_phone_number(value: str, *, minimum: int = 7) -> tuple[str, str]:
    """Return an allowed international prefix and its local number (stored in varchar(10))."""
    if not isinstance(value, str) or not _LOCAL_PHONE_CHARS.fullmatch(value.strip()):
        raise ValueError("Ingresa un teléfono con prefijo y solo dígitos.")
    normalized = value.strip()
    digits = re.sub(r"\D", "", normalized)
    prefix = None
    national = digits
    if normalized.startswith("+"):
        prefix = next((code for code in PHONE_LENGTHS if digits.startswith(code[1:])), None)
        if prefix is None:
            raise ValueError("El prefijo telefónico debe ser +51, +56, +57 o +52.")
        national = digits[len(prefix) - 1:]
    else:
        prefix = "+51"
        if len(digits) == 11 and digits.startswith("51"):
            national = digits[2:]
        elif len(digits) == 12 and digits[:2] in {"57", "52"}:
            prefix = f"+{digits[:2]}"
            national = digits[2:]
        elif len(digits) == 11 and digits.startswith("56"):
            prefix = "+56"
            national = digits[2:]
    low, high = PHONE_LENGTHS[prefix]
    if not minimum <= len(national) <= high or (minimum >= 9 and len(national) < low) or not national.isdigit():
        raise ValueError(f"El teléfono admite entre {minimum} y {high} dígitos locales para {prefix}.")
    if re.fullmatch(r"(\d)\1+", national):
        raise ValueError("No uses el mismo digito repetido en el telefono.")
    return prefix, national


def format_phone_number(prefix: str | None, local: str | None) -> str | None:
    if not local:
        return None
    return f"{prefix or '+51'}{local}"


def normalize_email(value: str | None) -> str | None:
    """Accept common provider addresses, normalize case, and allow an empty optional value."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Ingresa un correo válido, por ejemplo nombre@gmail.com.")
    candidate = value.strip()
    if not candidate:
        return None
    local, separator, domain = candidate.rpartition("@")
    normalized = f"{local}@{domain.casefold()}" if separator else candidate
    if (
        not separator
        or len(normalized) > 254
        or len(local) > 64
        or not _EMAIL.fullmatch(normalized)
        or ".." in local
        or len(domain) > 253
    ):
        raise ValueError("Ingresa un correo válido, por ejemplo nombre@gmail.com.")
    return normalized


def normalize_peru_mobile(value: str) -> str:
    """Store only the 9/10 local digits; dialing prefixes are kept in profile records."""
    try:
        _, local = split_phone_number(value, minimum=9)
        return local
    except ValueError as exc:
        raise ValueError("Ingresa un teléfono válido de 9 o 10 dígitos locales con prefijo admitido.") from exc


def normalize_supplier_phone(value: str | None) -> str | None:
    """Return the local supplier number; the country prefix is stored separately."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Ingresa un tel\u00e9fono de proveedor v\u00e1lido.")
    normalized = value.strip()
    if not normalized:
        return None
    if not _LOCAL_PHONE_CHARS.fullmatch(normalized):
        raise ValueError("El tel\u00e9fono del proveedor solo puede contener d\u00edgitos, espacios y + ( ) -.")
    digits = re.sub(r"\D", "", normalized)
    # Supplier phone_prefix defaults to +51 in the database; phone is VARCHAR(10).
    if digits.startswith("51") and len(digits) == 11:
        digits = digits[2:]
    if not 7 <= len(digits) <= 10:
        raise ValueError("Ingresa el numero local del proveedor (maximo 10 digitos); el prefijo se guarda por separado.")
    return digits
