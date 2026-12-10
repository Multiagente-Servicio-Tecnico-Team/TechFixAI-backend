"""Cuerpos de petición y respuesta. Las reglas repiten las del formulario del frontend.

Los atributos de Python están en inglés; las claves JSON del contrato siguen en español mediante alias
(nombre, apellido, telefono, usuario, rol), así el frontend, Postman y las APIs de los patrones no cambian.
"""
import re

from app.domain.contact_validation import normalize_peru_mobile
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError
from app.domain.contact_validation import split_phone_number

# Mismo patrón que la restricción chk_email_format del script de BD.
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
# Tipo de error que permite a la API indicar el campo "nombre" aunque el error sea del modelo completo.
FULL_NAME_ERROR = "full_name"


def check_password_policy(value: str) -> str:
    """Política común de registro y restablecimiento: 8 a 72 bytes, mayúscula, número y símbolo."""
    size = len(value.encode("utf-8"))
    checks = [
        8 <= size <= 72,
        re.search(r"[A-Z]", value),
        re.search(r"\d", value),
        re.search(r"[^A-Za-z0-9]", value),
    ]
    if not all(checks):
        raise ValueError("La contraseña debe tener entre 8 y 72 caracteres, una mayúscula, un número y un símbolo.")
    return value


def _normalize_email(value: str) -> str:
    email = value.strip().lower()
    if len(email) > 50 or not EMAIL_RE.match(email):
        raise ValueError("Ingresa un correo electrónico válido.")
    return email


class RegisterIn(BaseModel):
    model_config = ConfigDict(extra="ignore", validate_by_name=True, validate_by_alias=True)

    first_name: str = Field(alias="nombre", max_length=100)
    last_name: str | None = Field(default=None, alias="apellido", max_length=100)
    email: str = Field(max_length=50)
    phone: str = Field(alias="telefono", max_length=10)
    phone_prefix: str = Field(default="+51", max_length=4)
    password: str

    @model_validator(mode="before")
    @classmethod
    def split_international_phone(cls, values):
        if isinstance(values, dict):
            raw_phone = values.get("telefono", values.get("phone"))
            if raw_phone:
                prefix, local = split_phone_number(raw_phone, minimum=9)
                values = {**values, "telefono": local, "phone_prefix": prefix}
        return values

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        try:
            return normalize_peru_mobile(value)
        except ValueError as exc:
            raise ValueError("Ingresa el telefono con codigo de pais, por ejemplo +51987654321.") from exc

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return check_password_policy(value)

    @model_validator(mode="after")
    def split_full_name(self) -> "RegisterIn":
        first_name = " ".join(self.first_name.split())
        last_name = " ".join(self.last_name.split()) if self.last_name else None
        if last_name is None and " " in first_name:
            # El formulario de Figma tiene un solo campo "Nombre y Apellido".
            first_name, last_name = first_name.split(" ", 1)
        if len(f"{first_name} {last_name or ''}".strip()) < 3 or not first_name:
            raise PydanticCustomError(FULL_NAME_ERROR, "Ingresa tu nombre y apellido.")
        if len(first_name) > 100 or (last_name and len(last_name) > 100):
            raise PydanticCustomError(FULL_NAME_ERROR, "El nombre y el apellido admiten hasta 100 caracteres cada uno.")
        self.first_name, self.last_name = first_name, last_name or None
        return self


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: str = Field(max_length=50)
    password: str = Field(min_length=1, max_length=1024)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class PasswordRecoveryIn(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: str = Field(max_length=50)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_email(value)


class PasswordResetIn(BaseModel):
    model_config = ConfigDict(extra="ignore")

    token: str = Field(min_length=16, max_length=256)
    password: str

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return check_password_policy(value)


class UserOut(BaseModel):
    model_config = ConfigDict(validate_by_name=True, validate_by_alias=True, serialize_by_alias=True)

    id: int
    first_name: str = Field(alias="nombre")
    last_name: str | None = Field(alias="apellido")
    email: str
    role: str = Field(alias="rol")


class UserResponse(BaseModel):
    model_config = ConfigDict(validate_by_name=True, validate_by_alias=True, serialize_by_alias=True)

    user: UserOut = Field(alias="usuario")
