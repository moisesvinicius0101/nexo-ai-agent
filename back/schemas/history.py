from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MensagemHistorico(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    tool_name: str | None
    created_at: datetime
