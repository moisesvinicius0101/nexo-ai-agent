from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..database import get_db


DbSession = Annotated[Session, Depends(get_db)]
router = APIRouter(tags=["Infraestrutura"])


@router.get("/health", include_in_schema=False)
def verificar_saude(db: DbSession) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
