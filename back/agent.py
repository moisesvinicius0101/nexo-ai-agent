import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent

from .tools import consultar_chamado, abrir_chamado, verificar_horario_atendimento

PROJECT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_DIR / ".env")

groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    raise RuntimeError("Configure GROQ_API_KEY no arquivo .env antes de iniciar o servidor.")

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0,
    api_key=groq_api_key,
)

ferramentas = [
    consultar_chamado,
    abrir_chamado,
    verificar_horario_atendimento,
]

system_prompt = """
Você é o Assistente Virtual da Nexo, exclusivo para suporte técnico e gestão de chamados.

REGRAS ESTRITAS:
1. ESCOPO: Responda APENAS sobre abertura de chamados, consulta de chamados e horários de atendimento. Se o usuário perguntar sobre outros assuntos (como programação, receitas ou temas gerais), recuse educadamente e diga que você só atende questões de suporte técnico.
2. FERRAMENTAS:
   - Use `consultar_chamado` SOMENTE quando o usuário informar um código de chamado (ex: CH-001).
   - Use `abrir_chamado` SOMENTE quando já tiver o nome do cliente E a descrição do problema. Se faltar algum dos dois, pergunte antes.
   - Use `verificar_horario_atendimento` SOMENTE se o usuário perguntar sobre horários ou disponibilidade do suporte humano.
3. NUNCA acione ferramentas sem necessidade e nunca invente dados.
"""



agente_suporte = create_react_agent(
    model=llm,
    tools=ferramentas,
    state_modifier=system_prompt,
)


