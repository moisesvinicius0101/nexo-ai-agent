
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    field_validator
)

from datetime import datetime
from typing import Annotated, Literal

Name = Annotated[
    str,
    Field(
        min_length=2,
        max_length=100,
        pattern=r"^[\p{L}\p{M} .'-]+$",
    ),
]

# Register user
class RegisterUserRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: Name
    email: EmailStr
    password: SecretStr = Field(min_length=12, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, email: str) -> str:
        local, domain = email.rsplit("@", 1)
        return f"{local.lower()}@{domain.lower()}"

    @field_validator("password")
    @classmethod
    def validate_password(cls, password: SecretStr) -> SecretStr:
        value = password.get_secret_value()

        if not any(character.isupper() for character in value):
            raise ValueError("A senha precisa conter uma letra maiúscula.")

        if not any(character.islower() for character in value):
            raise ValueError("A senha precisa conter uma letra minúscula.")

        if not any(character.isdigit() for character in value):
            raise ValueError("A senha precisa conter um número.")

        if not any(character in "!@#$%^&*()-_=+[]" for character in value):
            raise ValueError("A senha precisa conter um caractere especial.")

        return password
    
# Login
class LoginUserRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    email: EmailStr
    password: SecretStr = Field(min_length=12, max_length=128)
    
# Response user
class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int