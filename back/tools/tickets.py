from datetime import datetime
from typing import Annotated
from uuid import uuid4
from zoneinfo import ZoneInfo

from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from sqlalchemy import select

from ..database import SessionLocal
from ..models import Ticket


@tool
def consultar_chamado(
    codigo_chamado: str,
    user_id: Annotated[int, InjectedState("user_id")],
) -> str:
    """Consulta o status e os detalhes de um chamado pelo código informado."""
    codigo = codigo_chamado.strip().upper()
    with SessionLocal() as session:
        chamado = session.scalar(
            select(Ticket).where(
                Ticket.code == codigo,
                Ticket.user_id == user_id,
            )
        )

    if chamado is None:
        return f"Chamado {codigo} não encontrado."

    return (
        f"Chamado {chamado.code} | Cliente: {chamado.customer_name or 'não informado'} | "
        f"Status: {chamado.status} | Descrição: {chamado.description}"
    )


@tool
def abrir_chamado(
    descricao_problema: str,
    user_id: Annotated[int, InjectedState("user_id")],
    user_name: Annotated[str, InjectedState("user_name")],
    nome_cliente: str | None = None,
) -> str:
    """Abre um chamado associado à pessoa autenticada e à descrição informada."""
    nome = (nome_cliente or "").strip() or user_name.strip()
    descricao = descricao_problema.strip()
    if not nome or len(nome) > 150 or not descricao or len(descricao) > 5000:
        return "Não foi possível abrir o chamado: confira o nome e a descrição do problema."
    if user_id <= 0:
        raise ValueError("O contexto do usuário autenticado é inválido.")

    with SessionLocal.begin() as session:
        chamado = Ticket(
            code=f"TMP-{uuid4().hex[:16]}",
            user_id=user_id,
            customer_name=nome,
            description=descricao,
        )
        session.add(chamado)
        session.flush()
        chamado.code = f"CH-{chamado.id:03d}"
        codigo = chamado.code

    return f"Chamado criado com sucesso! Código: {codigo}."


@tool
def verificar_horario_atendimento() -> str:
    """Informa se o suporte humano está aberto, considerando o horário de Brasília."""
    agora = datetime.now(ZoneInfo("America/Sao_Paulo"))
    if 8 <= agora.hour < 18:
        return f"Agora são {agora:%H}h. O suporte humano está online."
    return f"Agora são {agora:%H}h. O suporte humano está offline (08h às 18h)."
