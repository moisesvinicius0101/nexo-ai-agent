from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "0002_ticket_owner"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None

_TICKET_USER_FK = "fk_tickets_user_id_users"


def _ensure_ticket_owners() -> None:
    bind = op.get_bind()
    unowned_count = bind.scalar(
        sa.text("SELECT COUNT(*) FROM tickets WHERE user_id IS NULL")
    )
    if unowned_count:
        raise RuntimeError(
            f"Não é possível exigir um proprietário para tickets: "
            f"{unowned_count} chamado(s) estão sem user_id. "
            "Associe cada chamado ao usuário correto antes de executar esta migração."
        )

    orphaned_count = bind.scalar(
        sa.text(
            "SELECT COUNT(*) FROM tickets AS ticket "
            "LEFT JOIN users AS u ON u.id = ticket.user_id "
            "WHERE ticket.user_id IS NOT NULL AND u.id IS NULL"
        )
    )
    if orphaned_count:
        raise RuntimeError(
            f"Não é possível exigir uma referência válida para tickets: "
            f"{orphaned_count} chamado(s) apontam para usuários inexistentes. "
            "Corrija os user_id usando uma fonte confiável antes de migrar."
        )

    user_foreign_keys = [
        foreign_key
        for foreign_key in inspect(bind).get_foreign_keys("tickets")
        if foreign_key.get("constrained_columns") == ["user_id"]
        and foreign_key.get("referred_table") == "users"
    ]
    unnamed_constraints = [
        foreign_key for foreign_key in user_foreign_keys if not foreign_key.get("name")
    ]
    if unnamed_constraints:
        raise RuntimeError(
            "A chave estrangeira tickets.user_id precisa ter um nome antes "
            "de executar esta migração."
        )

    with op.batch_alter_table("tickets") as batch_op:
        for foreign_key in user_foreign_keys:
            batch_op.drop_constraint(foreign_key["name"], type_="foreignkey")
        batch_op.alter_column(
            "user_id",
            existing_type=sa.Integer(),
            nullable=False,
        )
        batch_op.create_foreign_key(
            _TICKET_USER_FK,
            "users",
            ["user_id"],
            ["id"],
            ondelete="CASCADE",
        )


def upgrade() -> None:
    _ensure_ticket_owners()


def downgrade() -> None:
    user_foreign_keys = [
        foreign_key
        for foreign_key in inspect(op.get_bind()).get_foreign_keys("tickets")
        if foreign_key.get("constrained_columns") == ["user_id"]
        and foreign_key.get("referred_table") == "users"
    ]
    with op.batch_alter_table("tickets") as batch_op:
        for foreign_key in user_foreign_keys:
            if foreign_key.get("name"):
                batch_op.drop_constraint(foreign_key["name"], type_="foreignkey")
        batch_op.alter_column(
            "user_id",
            existing_type=sa.Integer(),
            nullable=True,
        )
        batch_op.create_foreign_key(
            _TICKET_USER_FK,
            "users",
            ["user_id"],
            ["id"],
            ondelete="SET NULL",
        )
