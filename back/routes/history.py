
from fastapi import APIRouter
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import timezone
from ..database import SessionLocal
from ..models.agent import Conversa, Mensagem
from ..schemas.history import MensagemHistorico


app = APIRouter(prefix="/history", tags=["history"])




@app.get("/historico/{session_id}", response_model=list[MensagemHistorico])
def obter_historico(session_id: UUID):
    with SessionLocal() as session:
        conversa = session.scalar(
            select(Conversa).where(Conversa.session_id == str(session_id))
        )
        if conversa is None:
            return []
        mensagens = session.scalars(
            select(Mensagem)
            .where(Mensagem.conversa_id == conversa.id)
            .order_by(Mensagem.id)
        ).all()

    return [
        MensagemHistorico(
            id=mensagem.id,
            papel=mensagem.papel,
            conteudo=mensagem.conteudo,
            ferramenta=mensagem.ferramenta,
            criado_em=(
                mensagem.criado_em.replace(tzinfo=timezone.utc)
                if mensagem.criado_em.tzinfo is None
                else mensagem.criado_em
            ),
        )
        for mensagem in mensagens
    ]