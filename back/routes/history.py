from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..limite import limiter
from ..models import Chat, Message
from ..schemas.history import MensagemHistorico
from ..security import OptionalUserDep


DbSession = Annotated[Session, Depends(get_db)]
router = APIRouter(tags=["Histórico"])


@router.get(
    "/historico/{session_id}",
    response_model=list[MensagemHistorico],
)
@limiter.limit("60/minute")
def obter_historico(
    request: Request,
    response: Response,
    session_id: UUID,
    db: DbSession,
    usuario: OptionalUserDep,
) -> list[MensagemHistorico]:
    chat = db.scalar(select(Chat).where(Chat.session_id == str(session_id)))
    if chat is None:
        return []

    if chat.user_id is not None and (
        usuario is None or chat.user_id != usuario.id
    ):
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")

    mensagens = db.scalars(
        select(Message)
        .where(Message.chat_id == chat.id)
        .order_by(Message.id)
    ).all()
    return [MensagemHistorico.model_validate(mensagem) for mensagem in mensagens]
