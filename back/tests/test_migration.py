from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import URL

import back.database


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def upgrade_database(
    database_file: Path,
    monkeypatch,
    revision: str = "head",
) -> Config:
    database_url = URL.create("sqlite", database=str(database_file))
    monkeypatch.setattr(
        back.database,
        "DATABASE_URL",
        database_url.render_as_string(hide_password=False),
    )
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    command.upgrade(config, revision)
    return config


def test_fresh_migration_matches_orm_metadata(
    tmp_path: Path,
    monkeypatch,
) -> None:
    config = upgrade_database(tmp_path / "fresh.sqlite", monkeypatch)
    command.check(config)


def test_initial_migration_keeps_legacy_data_and_creates_new_tables(
    tmp_path: Path,
    monkeypatch,
) -> None:
    database_file = tmp_path / "legacy.sqlite"
    database_url = URL.create("sqlite", database=str(database_file))
    legacy_engine = create_engine(database_url)

    with legacy_engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE users ("
            "id INTEGER PRIMARY KEY, name VARCHAR(150) NOT NULL, "
            "email VARCHAR(255) NOT NULL, password VARCHAR(255) NOT NULL, "
            "created_at DATETIME NOT NULL)"
        )
        connection.exec_driver_sql(
            "CREATE TABLE conversas ("
            "id INTEGER PRIMARY KEY, session_id VARCHAR(100) NOT NULL UNIQUE, "
            "criada_em DATETIME NOT NULL)"
        )
        connection.exec_driver_sql(
            "CREATE TABLE mensagens ("
            "id INTEGER PRIMARY KEY, conversa_id INTEGER NOT NULL, "
            "papel VARCHAR(20) NOT NULL, conteudo TEXT NOT NULL, "
            "ferramenta VARCHAR(50), criado_em DATETIME NOT NULL)"
        )
        connection.exec_driver_sql(
            "CREATE TABLE chamados ("
            "id INTEGER PRIMARY KEY, codigo VARCHAR(20) NOT NULL, "
            "descricao TEXT NOT NULL, status VARCHAR(30) NOT NULL, "
            "criado_em DATETIME NOT NULL)"
        )
        connection.exec_driver_sql(
            "INSERT INTO users VALUES "
            "(3, 'Pessoa antiga', 'pessoa@example.com', 'argon2-hash', "
            "'2026-01-01 09:00:00')"
        )
        connection.exec_driver_sql(
            "INSERT INTO conversas VALUES "
            "(7, 'session-legacy', '2026-01-01 10:00:00')"
        )
        connection.exec_driver_sql(
            "INSERT INTO mensagens VALUES "
            "(11, 7, 'user', 'mensagem antiga', NULL, '2026-01-01 10:01:00')"
        )
        connection.exec_driver_sql(
            "INSERT INTO chamados VALUES "
            "(4, 'CH-004', 'Falha antiga', 'aberto', '2026-01-01 10:02:00')"
        )
    legacy_engine.dispose()

    config = upgrade_database(database_file, monkeypatch, "0001_initial_schema")

    migrated_engine = create_engine(database_url)
    inspector = inspect(migrated_engine)
    assert {"users", "chats", "messages", "tickets"} <= set(inspector.get_table_names())
    with migrated_engine.connect() as connection:
        assert connection.scalar(
            text("SELECT content FROM messages WHERE id = 11")
        ) == "mensagem antiga"
        assert connection.scalar(
            text("SELECT code FROM tickets WHERE id = 4")
        ) == "CH-004"
        assert connection.scalar(
            text("SELECT email FROM users WHERE id = 3")
        ) == "pessoa@example.com"
        assert connection.scalar(text("SELECT COUNT(*) FROM conversas")) == 1
        assert connection.scalar(text("SELECT COUNT(*) FROM chamados")) == 1
    migrated_engine.dispose()

    with pytest.raises(RuntimeError, match="sem user_id"):
        command.upgrade(config, "head")

    command.downgrade(config, "base")
    retained_engine = create_engine(database_url)
    retained_tables = set(inspect(retained_engine).get_table_names())
    assert {"users", "conversas", "mensagens", "chamados"} <= retained_tables
    assert not {"chats", "messages", "tickets"} & retained_tables
    retained_engine.dispose()
