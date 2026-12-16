
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models.user import User

_password_hasher = PasswordHasher()
_bearer_scheme = HTTPBearer(auto_error=False)
_DatabaseSession = Annotated[Session, Depends(get_db)]
_BearerCredentials = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(_bearer_scheme),
]


def criar_hash_senha(password: str) -> str:
    return _password_hasher.hash(password)


def verificar_senha(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (InvalidHashError, VerificationError):
        return False


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)
    claims = {
        "sub": str(user_id),
        "type": "access",
        "iat": now,
        "exp": expires_at,
    }
    return jwt.encode(
        claims,
        settings.secret_key.get_secret_value(),
        algorithm=settings.algorithm,
    )


def get_current_user(
    credentials: _BearerCredentials,
    db: _DatabaseSession,
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais inválidas ou token expirado.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized

    try:
        claims = jwt.decode(
            credentials.credentials,
            settings.secret_key.get_secret_value(),
            algorithms=[settings.algorithm],
            options={"require": ["exp", "sub", "type"]},
        )
        if claims.get("type") != "access":
            raise unauthorized
        user_id = int(claims["sub"])
    except (jwt.InvalidTokenError, TypeError, ValueError) as error:
        raise unauthorized from error

    user = db.get(User, user_id)
    if user is None:
        raise unauthorized

    return user


UserDep = Annotated[User, Depends(get_current_user)]