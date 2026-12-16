

from fastapi import APIRouter

from ..models import MensagemRequest, MensagemResponse
from ..services.chat_service import processar_mensagem

router = APIRouter(tags=["Chat"])


@router.post("/api/chat", response_model=MensagemResponse)
def conversar_com_agente(payload: MensagemRequest):
    return processar_mensagem(
        session_id=str(payload.session_id),
        mensagem=payload.mensagem,
    )