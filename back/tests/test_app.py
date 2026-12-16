from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from back.agents.agent import get_agent
from back.database import Base, get_db
from back.main import app
from back.routes.chat import _get_chat_agent
from back.tools import tickets as ticket_tools


class FakeAgent:
    def invoke(self, input):
        messages = [
            SimpleNamespace(
                type="human" if role == "user" else "ai",
                content=content,
                tool_calls=[],
            )
            for role, content in input["messages"]
        ]
        messages.append(
            SimpleNamespace(type="ai", content="Resposta de teste", tool_calls=[])
        )
        return {"messages": messages}


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[_get_chat_agent] = FakeAgent
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def register_and_login(client: TestClient, email: str) -> str:
    response = client.post(
        "/auth/register",
        json={
            "name": "Pessoa Teste",
            "email": email,
            "password": "ValidPassword123!",
        },
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": email, "password": "ValidPassword123!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_app_health_and_static_frontend(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/").status_code == 200


def test_authenticated_chat_history_is_only_visible_to_owner(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, "owner@example.com")
    other_token = register_and_login(client, "other@example.com")
    session_id = str(uuid4())

    response = client.post(
        "/api/chat",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"session_id": session_id, "mensagem": "Olá"},
    )
    assert response.status_code == 200
    assert response.json()["resposta"] == "Resposta de teste"
    assert response.headers["cache-control"] == "no-store"

    history_url = f"/historico/{session_id}"
    assert client.get(history_url).status_code == 404
    assert client.get(
        history_url,
        headers={"Authorization": f"Bearer {other_token}"},
    ).status_code == 404

    owner_history = client.get(
        history_url,
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert owner_history.status_code == 200
    assert [message["role"] for message in owner_history.json()] == [
        "user",
        "assistant",
    ]


def test_anonymous_chat_uses_uuid_session_and_persists_messages(
    client: TestClient,
) -> None:
    session_id = str(uuid4())
    response = client.post(
        "/api/chat",
        json={"session_id": session_id, "mensagem": "Preciso de ajuda"},
    )
    assert response.status_code == 200

    history = client.get(f"/historico/{session_id}")
    assert history.status_code == 200
    assert len(history.json()) == 2
    assert history.json()[-1]["content"] == "Resposta de teste"


def test_chat_request_rejects_extra_fields_and_invalid_session(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/chat",
        json={"session_id": "not-a-uuid", "mensagem": "Oi", "user_id": 1},
    )
    assert response.status_code == 422


def test_chat_reports_missing_groq_configuration(
    client: TestClient,
    monkeypatch,
) -> None:
    client.app.dependency_overrides.pop(_get_chat_agent)
    monkeypatch.setenv("GROQ_API_KEY", "")
    get_agent.cache_clear()

    response = client.post(
        "/api/chat",
        json={"session_id": str(uuid4()), "mensagem": "Olá"},
    )
    assert response.status_code == 503


def test_models_use_users_chats_messages_and_tickets() -> None:
    assert set(Base.metadata.tables) == {
        "users",
        "tickets",
        "chats",
        "messages",
    }


def test_ticket_tool_creates_code_within_database_limit(monkeypatch) -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(ticket_tools, "SessionLocal", test_session)

    result = ticket_tools.abrir_chamado.invoke(
        {
            "nome_cliente": "Pessoa Teste",
            "descricao_problema": "Falha ao acessar o sistema.",
        }
    )
    assert result.startswith("Chamado criado com sucesso! Código: CH-")
    engine.dispose()
