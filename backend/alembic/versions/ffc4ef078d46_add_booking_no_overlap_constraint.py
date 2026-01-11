"""add booking no-overlap constraint

Revision ID: ffc4ef078d46
Revises: 6d3f2fdc3d28
Create Date: 2026-01-10 12:27:07.648700

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ffc4ef078d46'
down_revision: Union[str, Sequence[str], None] = '6d3f2fdc3d28'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist;")

    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_constraint
                WHERE conname = 'no_overlapping_approved_active'
            ) THEN
                ALTER TABLE bookings
                ADD CONSTRAINT no_overlapping_approved_active
                EXCLUDE USING GIST (
                    resource_id WITH =,
                    tsrange(start_time, end_time, '[)') WITH &&
                )
                WHERE (status IN ('APPROVED', 'ACTIVE'));
            END IF;
        END $$;
    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE bookings
        DROP CONSTRAINT IF EXISTS no_overlapping_approved_active;
    """)
