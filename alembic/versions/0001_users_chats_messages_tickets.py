from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None

_TRACKING_TABLE = "_migration_0001_created_tables"


def _tables() -> set[str]:
    return set(inspect(op.get_bind()).get_table_names())


def _ensure_columns(table_name: str, required: set[str]) -> None:
    columns = {column["name"] for column in inspect(op.get_bind()).get_columns(table_name)}
    missing = required - columns
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise RuntimeError(
            f"A tabela existente '{table_name}' não corresponde ao modelo esperado; "
            f"faltam colunas: {missing_list}. Nenhum dado foi apagado."
        )


def _ensure_not_null(table_name: str, column_name: str, column_type: sa.types.TypeEngine) -> None:
    column = next(
        column
        for column in inspect(op.get_bind()).get_columns(table_name)
        if column["name"] == column_name
    )
    if not column["nullable"]:
        return
    has_nulls = op.get_bind().scalar(
        sa.text(
            f"SELECT 1 FROM {table_name} WHERE {column_name} IS NULL LIMIT 1"
        )
    )
    if has_nulls:
        raise RuntimeError(
            f"A tabela '{table_name}' contém valores nulos em '{column_name}'. "
            "Corrija esses registros antes de migrar."
        )
    with op.batch_alter_table(table_name) as batch_op:
        batch_op.alter_column(
            column_name,
            existing_type=column_type,
            nullable=False,
        )


def _ensure_unique(table_name: str, column_name: str, constraint_name: str) -> None:
    inspector = inspect(op.get_bind())
    unique_constraints = inspector.get_unique_constraints(table_name)
    unique_indexes = inspector.get_indexes(table_name)
    has_unique = any(
        set(constraint.get("column_names") or []) == {column_name}
        for constraint in unique_constraints
    ) or any(
        index.get("unique")
        and set(index.get("column_names") or []) == {column_name}
        for index in unique_indexes
    )
    if has_unique:
        return

    duplicate = op.get_bind().scalar(
        sa.text(
            f"SELECT 1 FROM {table_name} "
            f"GROUP BY {column_name} HAVING COUNT(*) > 1 LIMIT 1"
        )
    )
    if duplicate:
        raise RuntimeError(
            f"A tabela '{table_name}' contém valores duplicados em "
            f"'{column_name}'. Corrija-os antes de migrar."
        )
    with op.batch_alter_table(table_name) as batch_op:
        batch_op.create_unique_constraint(constraint_name, [column_name])


def _record_created(table_name: str) -> None:
    op.get_bind().execute(
        sa.text(
            f"INSERT INTO {_TRACKING_TABLE} (table_name) VALUES (:table_name)"
        ),
        {"table_name": table_name},
    )


def _create_users() -> bool:
    if "users" in _tables():
        _ensure_columns("users", {"id", "name", "email", "password", "created_at"})
        _ensure_not_null("users", "email", sa.String(length=255))
        _ensure_unique("users", "email", "uq_users_email")
        return False
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    _record_created("users")
    return True


def _create_chats() -> bool:
    if "chats" in _tables():
        _ensure_columns("chats", {"id", "session_id", "user_id", "created_at"})
        _ensure_unique("chats", "session_id", "uq_chats_session_id")
        return False
    op.create_table(
        "chats",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_id", sa.String(length=100), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_chats_user_id_users", ondelete="CASCADE"
        ),
        sa.UniqueConstraint("session_id", name="uq_chats_session_id"),
    )
    op.create_index("ix_chats_user_id", "chats", ["user_id"])
    _record_created("chats")
    return True


def _create_messages() -> bool:
    if "messages" in _tables():
        _ensure_columns(
            "messages",
            {"id", "chat_id", "role", "content", "tool_name", "created_at"},
        )
        return False
    op.create_table(
        "messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("chat_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("tool_name", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "role IN ('user', 'assistant', 'tool')",
            name="ck_messages_role",
        ),
        sa.ForeignKeyConstraint(
            ["chat_id"], ["chats.id"], name="fk_messages_chat_id_chats", ondelete="CASCADE"
        ),
    )
    op.create_index("ix_messages_chat_id", "messages", ["chat_id"])
    _record_created("messages")
    return True


def _create_tickets() -> bool:
    if "tickets" in _tables():
        _ensure_columns(
            "tickets",
            {"id", "code", "user_id", "customer_name", "description", "status", "created_at"},
        )
        _ensure_unique("tickets", "code", "uq_tickets_code")
        return False
    op.create_table(
        "tickets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("customer_name", sa.String(length=150), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="aberto", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_tickets_user_id_users", ondelete="SET NULL"
        ),
        sa.UniqueConstraint("code", name="uq_tickets_code"),
    )
    op.create_index("ix_tickets_user_id", "tickets", ["user_id"])
    _record_created("tickets")
    return True


def _copy_legacy_chats(chats_created: bool) -> None:
    tables = _tables()
    if not chats_created or "conversas" not in tables:
        return
    _ensure_columns("conversas", {"id", "session_id", "criada_em"})
    op.execute(
        sa.text(
            "INSERT INTO chats (id, session_id, user_id, created_at) "
            "SELECT id, session_id, NULL, COALESCE(criada_em, CURRENT_TIMESTAMP) "
            "FROM conversas"
        )
    )


def _copy_legacy_messages(messages_created: bool) -> None:
    if not messages_created or "mensagens" not in _tables():
        return
    _ensure_columns(
        "mensagens",
        {"id", "conversa_id", "papel", "conteudo", "ferramenta", "criado_em"},
    )
    op.execute(
        sa.text(
            "INSERT INTO messages "
            "(id, chat_id, role, content, tool_name, created_at) "
            "SELECT id, conversa_id, papel, conteudo, ferramenta, "
            "COALESCE(criado_em, CURRENT_TIMESTAMP) FROM mensagens "
            "WHERE papel IN ('user', 'assistant', 'tool')"
        )
    )


def _copy_legacy_tickets(tickets_created: bool) -> None:
    if not tickets_created or "chamados" not in _tables():
        return
    _ensure_columns(
        "chamados",
        {"id", "codigo", "descricao", "status", "criado_em"},
    )
    op.execute(
        sa.text(
            "INSERT INTO tickets "
            "(id, code, user_id, customer_name, description, status, created_at) "
            "SELECT id, codigo, NULL, NULL, descricao, status, "
            "COALESCE(criado_em, CURRENT_TIMESTAMP) FROM chamados"
        )
    )


def _reset_postgres_sequences(table_names: tuple[str, ...]) -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    connection = op.get_bind()
    for table_name in table_names:
        sequence = connection.scalar(
            sa.text(
                "SELECT pg_get_serial_sequence(:table_name, 'id')"
            ),
            {"table_name": table_name},
        )
        if sequence:
            maximum_id = connection.scalar(
                sa.text(f"SELECT MAX(id) FROM {table_name}")
            )
            connection.execute(
                sa.text(
                    "SELECT setval(CAST(:sequence AS regclass), :value, :called)"
                ),
                {
                    "sequence": sequence,
                    "value": maximum_id or 1,
                    "called": maximum_id is not None,
                },
            )


def upgrade() -> None:
    if _TRACKING_TABLE not in _tables():
        op.create_table(
            _TRACKING_TABLE,
            sa.Column("table_name", sa.String(length=50), primary_key=True),
        )

    users_created = _create_users()
    chats_created = _create_chats()
    messages_created = _create_messages()
    tickets_created = _create_tickets()
    _copy_legacy_chats(chats_created)
    _copy_legacy_messages(messages_created)
    _copy_legacy_tickets(tickets_created)
    created_tables = tuple(
        name
        for name, created in (
            ("users", users_created),
            ("chats", chats_created),
            ("messages", messages_created),
            ("tickets", tickets_created),
        )
        if created
    )
    _reset_postgres_sequences(created_tables)


def downgrade() -> None:
    if _TRACKING_TABLE not in _tables():
        return
    created = {
        row[0]
        for row in op.get_bind().execute(
            sa.text(f"SELECT table_name FROM {_TRACKING_TABLE}")
        )
    }
    for table_name in ("tickets", "messages", "chats", "users"):
        if table_name in created:
            op.drop_table(table_name)
    op.drop_table(_TRACKING_TABLE)
