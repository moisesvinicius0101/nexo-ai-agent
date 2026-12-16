


import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent

from .tools import consultar_chamado, abrir_chamado, verificar_horario_atendimento

# Aqui é a LLM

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