"""add booking overlap constraint

Revision ID: 6d3f2fdc3d28
Revises: b3aae36f9d45
Create Date: 2026-01-10 12:02:50.851422

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6d3f2fdc3d28'
down_revision: Union[str, Sequence[str], None] = 'b3aae36f9d45'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable extension required for exclusion constraints
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist;")

    # Add exclusion constraint using an inline range expression
    op.execute("""
        ALTER TABLE bookings
        ADD CONSTRAINT no_overlapping_approved_active
        EXCLUDE USING GIST (
            resource_id WITH =,
            tstzrange(
                start_time AT TIME ZONE 'UTC',
                end_time   AT TIME ZONE 'UTC',
                '[)'
            ) WITH &&
        )
        WHERE (status IN ('APPROVED', 'ACTIVE'));
    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE bookings
        DROP CONSTRAINT IF EXISTS no_overlapping_approved_active;
    """)