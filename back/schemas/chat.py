
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints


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
