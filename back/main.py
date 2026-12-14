import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import select, text

from .agent import agente_suporte
from .database import Base, SessionLocal, engine
from .models import Conversa, Mensagem

PROJECT_DIR = Path(__file__).resolve().parent.parent
FRONT_DIR = PROJECT_DIR / "front"
ASSETS_DIR = FRONT_DIR / "assets"
ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("ALLOWED_ORIGINS", "*").split(",")
    if origin.strip()
]
if not ALLOWED_ORIGINS:
    ALLOWED_ORIGINS = ["*"]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Agente de Suporte IA",
    version="1.0.0",
    lifespan=lifespan,
)
app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def adicionar_cabecalhos_seguros(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path not in {"/docs", "/redoc"}:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "base-uri 'self'; "
            "connect-src 'self'; "
            "font-src 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none'; "
            "img-src 'self' data:; "
            "object-src 'none'; "
            "script-src 'self'; "
            "style-src 'self'"
        )
    if request.url.path in {"/api/chat", "/chat"} or request.url.path.startswith("/historico/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/", include_in_schema=False)
def servir_frontend():
    return FileResponse(FRONT_DIR / "index.html")


class MensagemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    mensagem: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=4000),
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


@app.get("/health", include_in_schema=False)
def verificar_saude():
    with SessionLocal() as session:
        session.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/historico/{session_id}", response_model=list[MensagemHistorico])
def obter_historico(session_id: UUID):
    with SessionLocal() as session:
        conversa = session.scalar(
            select(Conversa).where(Conversa.session_id == str(session_id))
        )
        if conversa is None:
            return []
        mensagens = session.scalars(
            select(Mensagem)
            .where(Mensagem.conversa_id == conversa.id)
            .order_by(Mensagem.id)
        ).all()

    return [
        MensagemHistorico(
            id=mensagem.id,
            papel=mensagem.papel,
            conteudo=mensagem.conteudo,
            ferramenta=mensagem.ferramenta,
            criado_em=(
                mensagem.criado_em.replace(tzinfo=timezone.utc)
                if mensagem.criado_em.tzinfo is None
                else mensagem.criado_em
            ),
        )
        for mensagem in mensagens
    ]


@app.post("/api/chat", response_model=MensagemResponse)
@app.post("/chat", response_model=MensagemResponse, include_in_schema=False)
def conversar_com_agente(payload: MensagemRequest):
    session_id = str(payload.session_id)
    with SessionLocal.begin() as session:
        conversa = session.scalar(
            select(Conversa).where(Conversa.session_id == session_id)
        )
        if conversa is None:
            conversa = Conversa(session_id=session_id)
            session.add(conversa)
            session.flush()

        conversa_id = conversa.id
        historico = session.scalars(
            select(Mensagem)
            .where(
                Mensagem.conversa_id == conversa_id,
                Mensagem.papel.in_(("user", "assistant")),
            )
            .order_by(Mensagem.id)
        ).all()
        contexto = [(mensagem.papel, mensagem.conteudo) for mensagem in historico]
        session.add(
            Mensagem(
                conversa_id=conversa_id,
                papel="user",
                conteudo=payload.mensagem,
            )
        )

    contexto_agente = contexto[-40:]

    resultado = agente_suporte.invoke(
        {"messages": [*contexto_agente, ("user", payload.mensagem)]},
    )

    mensagens = resultado["messages"]
    resposta_final = mensagens[-1].content
    mensagens_novas = mensagens[len(contexto_agente) + 1 :]

    ferramentas_usadas = []
    for msg in mensagens_novas:
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            for call in msg.tool_calls:
                nome_ferramenta = call.get("name")
                if nome_ferramenta and nome_ferramenta not in ferramentas_usadas:
                    ferramentas_usadas.append(nome_ferramenta)

    with SessionLocal.begin() as session:
        for msg in mensagens_novas:
            if getattr(msg, "type", None) == "tool":
                conteudo = msg.content
                if not isinstance(conteudo, str):
                    conteudo = str(conteudo)
                nome_ferramenta = getattr(msg, "name", None)
                session.add(
                    Mensagem(
                        conversa_id=conversa_id,
                        papel="tool",
                        conteudo=conteudo,
                        ferramenta=nome_ferramenta[:50] if nome_ferramenta else None,
                    )
                )
        session.add(
            Mensagem(
                conversa_id=conversa_id,
                papel="assistant",
                conteudo=resposta_final,
                ferramenta=", ".join(ferramentas_usadas)[:50] or None,
            )
        )

    return MensagemResponse(
        resposta=resposta_final,
        ferramentas_usadas=ferramentas_usadas,
    )
