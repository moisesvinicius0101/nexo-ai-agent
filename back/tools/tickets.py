from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from langchain_core.tools import tool
from sqlalchemy import select

from ..database import SessionLocal
from ..models import Ticket


@tool
def consultar_chamado(codigo_chamado: str) -> str:
    """Consulta o status e os detalhes de um chamado pelo código informado."""
    codigo = codigo_chamado.strip().upper()
    with SessionLocal() as session:
        chamado = session.scalar(select(Ticket).where(Ticket.code == codigo))

    if chamado is None:
        return f"Chamado {codigo} não encontrado."

    return (
        f"Chamado {chamado.code} | Cliente: {chamado.customer_name or 'não informado'} | "
        f"Status: {chamado.status} | Descrição: {chamado.description}"
    )


@tool
def abrir_chamado(nome_cliente: str, descricao_problema: str) -> str:
    """Abre um chamado quando o cliente e a descrição do problema foram informados."""
    nome = nome_cliente.strip()
    descricao = descricao_problema.strip()
    if not nome or len(nome) > 150 or not descricao or len(descricao) > 5000:
        return "Não foi possível abrir o chamado: confira o nome e a descrição do problema."

    with SessionLocal.begin() as session:
        chamado = Ticket(
            code=f"TMP-{uuid4().hex[:16]}",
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
