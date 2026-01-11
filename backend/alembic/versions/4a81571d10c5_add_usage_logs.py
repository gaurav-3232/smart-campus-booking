"""add usage logs

Revision ID: 4a81571d10c5
Revises: 6ae08bf2f211
Create Date: 2026-01-10 18:07:36.097068
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = "4a81571d10c5"
down_revision = "6ae08bf2f211"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "usage_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True),

        sa.Column(
            "booking_id",
            sa.BigInteger(),
            sa.ForeignKey("bookings.id", ondelete="SET NULL"),
            nullable=True,
        ),

        sa.Column(
            "resource_id",
            sa.BigInteger(),
            sa.ForeignKey("resources.id", ondelete="CASCADE"),
            nullable=False,
        ),

        sa.Column(
            "user_id",
            sa.BigInteger(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),

        sa.Column("action", sa.String(length=50), nullable=False),

        sa.Column(
            "at_time",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),

        sa.Column(
            "details",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
    )

    op.create_index(
        "ix_usage_logs_resource_time",
        "usage_logs",
        ["resource_id", "at_time"],
    )

    op.create_index(
        "ix_usage_logs_action_time",
        "usage_logs",
        ["action", "at_time"],
    )


def downgrade():
    op.drop_index("ix_usage_logs_action_time", table_name="usage_logs")
    op.drop_index("ix_usage_logs_resource_time", table_name="usage_logs")
    op.drop_table("usage_logs")
