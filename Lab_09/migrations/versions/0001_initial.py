"""Create researchers and experiments (initial schema without notes).

Revision ID: 0001_initial
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "researchers",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=120), nullable=False, unique=True),
        sa.CheckConstraint("length(trim(name)) > 0", name="ck_researcher_name"),
    )
    op.create_table(
        "experiments",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("researcher_id", sa.Integer(), sa.ForeignKey("researchers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("parameter", sa.String(length=80), nullable=False),
        sa.Column("result", sa.Float(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.CheckConstraint("length(trim(name)) > 0", name="ck_experiment_name"),
        sa.CheckConstraint("length(trim(parameter)) > 0", name="ck_parameter"),
        sa.CheckConstraint("result BETWEEN -1000000000000 AND 1000000000000", name="ck_result_range"),
    )
    op.create_index("ix_experiments_researcher_id", "experiments", ["researcher_id"])
    op.create_index("ix_experiments_date", "experiments", ["date"])


def downgrade() -> None:
    op.drop_index("ix_experiments_date", table_name="experiments")
    op.drop_index("ix_experiments_researcher_id", table_name="experiments")
    op.drop_table("experiments")
    op.drop_table("researchers")
