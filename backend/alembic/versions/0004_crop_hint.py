"""diagnoses.crop_hint: the crop the farmer picked before uploading (narrows the closed list)

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-03
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("diagnoses", sa.Column("crop_hint", sa.String(length=40), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("diagnoses") as b:
        b.drop_column("crop_hint")
