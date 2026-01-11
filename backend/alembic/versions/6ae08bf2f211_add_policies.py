"""add policies

Revision ID: 6ae08bf2f211
Revises: ffc4ef078d46
Create Date: 2026-01-10 16:25:48.020969

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '6ae08bf2f211'
down_revision: Union[str, Sequence[str], None] = 'ffc4ef078d46'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.create_table(
        "policies",
        sa.Column("id", sa.BigInteger(), primary_key=True),

        sa.Column("scope", sa.String(length=30), nullable=False),
        # GLOBAL / DEPARTMENT / RESOURCE_TYPE / RESOURCE

        sa.Column("scope_ref_id", sa.BigInteger(), nullable=True),
        # department_id or resource_id

        sa.Column("scope_ref_text", sa.String(length=50), nullable=True),
        # resource_type like LAB / ROOM / EQUIPMENT

        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),

        sa.Column(
            "rules",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),

        sa.Column(
            "created_by",
            sa.BigInteger(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),

        sa.UniqueConstraint(
            "scope",
            "scope_ref_id",
            "scope_ref_text",
            "version",
            name="uq_policy_scope_version",
        ),
    )

    op.create_index("ix_policies_scope", "policies", ["scope"])
    op.create_index("ix_policies_active", "policies", ["is_active"])

    # Only ONE active policy per scope+ref
    op.execute("""
        CREATE UNIQUE INDEX uq_active_policy_per_scope
        ON policies(scope, scope_ref_id, scope_ref_text)
        WHERE is_active = true;
    """)


def downgrade():
    op.execute("DROP INDEX IF EXISTS uq_active_policy_per_scope;")
    op.drop_index("ix_policies_active", table_name="policies")
    op.drop_index("ix_policies_scope", table_name="policies")
    op.drop_table("policies")
