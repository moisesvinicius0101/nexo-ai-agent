from datetime import datetime
from datetime import timezone
from uuid import uuid4

from langchain_core.tools import tool
from sqlalchemy import func, select

from .database import SessionLocal
from .models import Chamado, Usuario


@tool
def consultar_chamado(codigo_chamado: str) -> str:
    """Consulta o status e os detalhes de um chamado técnico pelo código (ex: CH-001)."""
    codigo = codigo_chamado.strip().lower()
    with SessionLocal() as session:
        resultado = session.execute(
            select(Chamado, Usuario)
            .join(Usuario, Chamado.usuario_id == Usuario.id)
            .where(func.lower(Chamado.codigo) == codigo)
        ).first()

    if resultado is None:
        return f"Chamado {codigo_chamado} não encontrado no sistema."

    chamado, usuario = resultado
    criado_em = chamado.criado_em
    if criado_em.tzinfo is None:
        criado_em = criado_em.replace(tzinfo=timezone.utc)
    data_abertura = criado_em.astimezone(timezone.utc).isoformat()
    return (
        f"Chamado {chamado.codigo} | Cliente: {usuario.nome} | "
        f"Status: {chamado.status} | Descrição: {chamado.descricao} | "
        f"Aberto em: {data_abertura}"
    )


@tool
def abrir_chamado(nome_cliente: str, descricao_problema: str) -> str:
    """Abre um novo chamado técnico no sistema quando o usuário relata um problema novo."""
    nome = nome_cliente.strip()
    descricao = descricao_problema.strip()
    if not nome or len(nome) > 150 or not descricao:
        return "Não foi possível abrir o chamado: informe um nome válido e a descrição do problema."

    with SessionLocal.begin() as session:
        usuario = session.scalar(
            select(Usuario).where(func.lower(Usuario.nome) == nome.lower())
        )
        if usuario is None:
            usuario = Usuario(nome=nome)
            session.add(usuario)
            session.flush()

        chamado = Chamado(
            codigo=f"TMP-{uuid4().hex[:16]}",
            usuario_id=usuario.id,
            descricao=descricao,
        )
        session.add(chamado)
        session.flush()
        chamado.codigo = f"CH-{chamado.id:03d}"
        codigo = chamado.codigo

    return f"Chamado criado com sucesso! Código: {codigo}. Nossa equipe técnica já foi notificada."


@tool
def verificar_horario_atendimento() -> str:
    """Verifica a hora atual e informa se o suporte humano está online."""
    hora_atual = datetime.now().hour
    if 8 <= hora_atual < 18:
        return f"Agora são {hora_atual}h. O suporte humano está ONLINE."
    return f"Agora são {hora_atual}h. O suporte humano está OFFLINE (atendimento das 08h às 18h)."
