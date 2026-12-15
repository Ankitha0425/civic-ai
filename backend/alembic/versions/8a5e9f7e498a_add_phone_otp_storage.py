
"""add phone otp storage

Revision ID: 8a5e9f7e498a
Revises: e8a1a2d147d8
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "8a5e9f7e498a"
down_revision: Union[str, Sequence[str], None] = "e8a1a2d147d8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "phone_otps",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("otp_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_index(
        "ix_phone_otps_phone",
        "phone_otps",
        ["phone"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_phone_otps_phone", table_name="phone_otps")
    op.drop_table("phone_otps")
