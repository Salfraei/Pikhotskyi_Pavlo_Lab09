"""Add notes to experiments per individual variant 15.

Revision ID: 0002_notes
Revises: 0001_initial
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_notes"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("experiments") as batch:
        batch.add_column(sa.Column("notes", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("experiments") as batch:
        batch.drop_column("notes")
