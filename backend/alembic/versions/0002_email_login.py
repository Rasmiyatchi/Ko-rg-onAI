"""login by e-mail: users.email (unique), phone becomes an optional contact, otp_codes keyed by e-mail

Owner decision 2026-12-01: registration and login by e-mail + 6-digit code instead of SMS.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-01
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("DELETE FROM otp_codes")  # SMS codes are meaningless now
    op.drop_index("ix_otp_codes_phone", table_name="otp_codes")
    op.drop_index("ix_users_phone", table_name="users")
    # structural changes first (SQLite rebuilds the table in batch mode), indexes afterwards
    with op.batch_alter_table("otp_codes") as b:
        b.alter_column("phone", new_column_name="email", existing_type=sa.String(16), type_=sa.String(254),
                       existing_nullable=False)
    with op.batch_alter_table("users") as b:
        b.add_column(sa.Column("email", sa.String(254), nullable=True))
        b.alter_column("phone", existing_type=sa.String(16), nullable=True)
    op.create_index("ix_otp_codes_email", "otp_codes", ["email"], unique=False)
    op.create_index("ix_users_phone", "users", ["phone"], unique=False)
    op.create_index("ix_users_email", "users", ["email"], unique=True)


def downgrade() -> None:
    op.execute("DELETE FROM otp_codes")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_phone", table_name="users")
    op.drop_index("ix_otp_codes_email", table_name="otp_codes")
    with op.batch_alter_table("users") as b:
        b.drop_column("email")
        b.alter_column("phone", existing_type=sa.String(16), nullable=False)  # fails if e-mail-only users exist
    with op.batch_alter_table("otp_codes") as b:
        b.alter_column("email", new_column_name="phone", existing_type=sa.String(254), type_=sa.String(16),
                       existing_nullable=False)
    op.create_index("ix_users_phone", "users", ["phone"], unique=True)
    op.create_index("ix_otp_codes_phone", "otp_codes", ["phone"], unique=False)
