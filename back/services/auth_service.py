

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models.user import User
from ..schemas.user import (
    LoginUserRequest,
    RegisterUserRequest,
    TokenResponse,
)

from ..config import settings
from ..security import create_access_token, criar_hash_senha, verificar_senha

class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def register(self, data: RegisterUserRequest) -> User:
        email = str(data.email).lower()

        existente = self.db.scalar(
            select(User).where(User.email == email)
        )

        if existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Este email já está cadastrado.",
            )

        password_hash = criar_hash_senha(
            data.password.get_secret_value()
        )

        usuario = User(
            name=data.name,
            email=email,
            password=password_hash,
        )

        self.db.add(usuario)
        try:
            self.db.commit()
        except IntegrityError as error:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Este email já está cadastrado.",
            ) from error

        self.db.refresh(usuario)
        return usuario
    
    
    def login(self, data: LoginUserRequest) -> TokenResponse:
        email = str(data.email).lower()

        usuario = self.db.scalar(
            select(User).where(User.email == email)
        )

        if usuario is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email ou senha inválidos.",
            )

        senha_valida = verificar_senha(
            data.password.get_secret_value(),
            usuario.password,
        )

        if not senha_valida:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email ou senha inválidos.",
            )

        return TokenResponse(
            access_token=create_access_token(usuario.id),
            expires_in=settings.access_token_expire_minutes * 60,
        )