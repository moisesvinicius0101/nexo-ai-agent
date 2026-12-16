
from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session
from typing import Annotated

from ..database import get_db
from ..limite import limiter
from ..schemas.user import (
    LoginUserRequest,
    RegisterUserRequest,
    TokenResponse,
    UserResponse,
)
from ..security import UserDep
from ..services.auth_service import AuthService


DbSession = Annotated[Session, Depends(get_db)]

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/register", status_code=201, response_model=UserResponse)
@limiter.limit("5/hour")
def register(
    request: Request,
    response: Response,
    data: RegisterUserRequest,
    db: DbSession,
) -> UserResponse:
    return AuthService(db).register(data)


@router.post("/login", response_model=TokenResponse)
@limiter.limit("10/minute")
def login(
    request: Request,
    response: Response,
    data: LoginUserRequest,
    db: DbSession,
) -> TokenResponse:
    return AuthService(db).login(data)


@router.get("/me", response_model=UserResponse)
def get_me(current_user: UserDep) -> UserResponse:
    return current_user