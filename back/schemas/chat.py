
from datetime import datetime
from typing import Annotated
from pydantic import BaseModel, ConfigDict
from pydantic.constraints import StringConstraints
from uuid import UUID

class MensagemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    mensagem: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=2000),
    ]


class MensagemResponse(BaseModel):
    resposta: str
    ferramentas_usadas: list[str]


class MensagemHistorico(BaseModel):
    id: int
    papel: str
    conteudo: str
    ferramenta: str | None
    criado_em: datetime
