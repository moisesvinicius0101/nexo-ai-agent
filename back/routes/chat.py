from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from ..agents.agent import get_agent
from ..database import get_db
from ..limite import limiter
from ..schemas.chat import MensagemRequest, MensagemResponse
from ..security import OptionalUserDep
from ..services.chat_service import ChatAgent, processar_mensagem


DbSession = Annotated[Session, Depends(get_db)]

router = APIRouter(tags=["Chat"])


def _get_chat_agent() -> ChatAgent:
    try:
        return get_agent()
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="O serviço de IA não está configurado.",
        ) from error


ChatAgentDep = Annotated[ChatAgent, Depends(_get_chat_agent)]


@router.post("/api/chat", response_model=MensagemResponse)
@router.post("/chat", response_model=MensagemResponse, include_in_schema=False)
@limiter.limit("20/minute")
def conversar_com_agente(
    request: Request,
    response: Response,
    payload: MensagemRequest,
    db: DbSession,
    agente: ChatAgentDep,
    usuario: OptionalUserDep,
) -> MensagemResponse:
    try:
        resposta, ferramentas = processar_mensagem(
            db=db,
            session_id=payload.session_id,
            mensagem=payload.mensagem,
            agente=agente,
            usuario=usuario,
        )
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="O serviço de IA não está disponível no momento.",
        ) from error

    return MensagemResponse(
        resposta=resposta,
        ferramentas_usadas=ferramentas,
    )
