import os
from functools import lru_cache

from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent
from langgraph.prebuilt.chat_agent_executor import AgentState as ReActAgentState

from .prompts import system_prompt
from ..tools.tickets import (
    abrir_chamado,
    consultar_chamado,
    verificar_horario_atendimento,
)


class UserAgentState(ReActAgentState, total=False):
    user_id: int
    user_name: str


@lru_cache(maxsize=1)
def get_agent():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY não está configurada.")

    model = ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0,
        api_key=api_key,
    )
    return create_react_agent(
        model=model,
        tools=[consultar_chamado, abrir_chamado, verificar_horario_atendimento],
        state_schema=UserAgentState,
        state_modifier=system_prompt,
    )
