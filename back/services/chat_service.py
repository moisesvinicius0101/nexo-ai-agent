from typing import Any, Protocol
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import Chat, Message, User


class ChatAgent(Protocol):
    def invoke(self, input: dict[str, Any]) -> dict[str, Any]: ...


def processar_mensagem(
    db: Session,
    session_id: UUID,
    mensagem: str,
    agente: ChatAgent,
    usuario: User | None,
) -> tuple[str, list[str]]:
    chat = db.scalar(
        select(Chat)
        .where(Chat.session_id == str(session_id))
        .with_for_update()
    )
    if chat is None:
        chat = Chat(
            session_id=str(session_id),
            user_id=usuario.id if usuario else None,
        )
        db.add(chat)
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            chat = db.scalar(
                select(Chat)
                .where(Chat.session_id == str(session_id))
                .with_for_update()
            )
            if chat is None:
                raise

    if chat.user_id is not None and (
        usuario is None or chat.user_id != usuario.id
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversa não encontrada.",
        )
    if chat.user_id is None and usuario is not None:
        chat.user_id = usuario.id

    historico = db.scalars(
        select(Message)
        .where(
            Message.chat_id == chat.id,
            Message.role.in_(("user", "assistant")),
        )
        .order_by(Message.id.desc())
        .limit(40)
    ).all()
    contexto = [(message.role, message.content) for message in reversed(historico)]
    chat_id = chat.id
    db.add(Message(chat_id=chat_id, role="user", content=mensagem))
    db.commit()

    resultado = agente.invoke({"messages": [*contexto, ("user", mensagem)]})
    mensagens = resultado.get("messages")
    if not isinstance(mensagens, list) or not mensagens:
        raise RuntimeError("O agente retornou uma resposta vazia ou inválida.")

    resposta_final = mensagens[-1].content
    if not isinstance(resposta_final, str):
        resposta_final = str(resposta_final)

    mensagens_novas = mensagens[len(contexto) + 1 :]
    ferramentas_usadas: list[str] = []
    for msg in mensagens_novas:
        for chamada in getattr(msg, "tool_calls", []) or []:
            nome = chamada.get("name")
            if isinstance(nome, str) and nome and nome not in ferramentas_usadas:
                ferramentas_usadas.append(nome)

        if getattr(msg, "type", None) == "tool":
            conteudo = msg.content
            if not isinstance(conteudo, str):
                conteudo = str(conteudo)
            nome_ferramenta = getattr(msg, "name", None)
            db.add(
                Message(
                    chat_id=chat_id,
                    role="tool",
                    content=conteudo,
                    tool_name=(
                        nome_ferramenta[:50]
                        if isinstance(nome_ferramenta, str)
                        else None
                    ),
                )
            )

    db.add(
        Message(
            chat_id=chat_id,
            role="assistant",
            content=resposta_final,
            tool_name=", ".join(ferramentas_usadas)[:50] or None,
        )
    )
    db.commit()
    return resposta_final, ferramentas_usadas
