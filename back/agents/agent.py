
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_DIR / ".env")


agente_suporte = create_react_agent(
    model=llm,
    tools=ferramentas,
    state_modifier=system_prompt,
)


