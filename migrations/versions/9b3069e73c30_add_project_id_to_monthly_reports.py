"""add project_id to monthly_reports

Revision ID: 9b3069e73c30
Revises: 5f6a7b8c9d0e
Create Date: 2026-12-04 21:03:29.778739

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "9b3069e73c30"
down_revision: Union[str, Sequence[str], None] = "5f6a7b8c9d0e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("monthly_reports", sa.Column("project_id", sa.UUID(), nullable=True))
    op.drop_constraint(
        "uq_monthly_reports_student_period_title", "monthly_reports", type_="unique"
    )
    op.create_index(
        op.f("ix_monthly_reports_project_id"),
        "monthly_reports",
        ["project_id"],
        unique=False,
    )
    op.create_unique_constraint(
        "uq_monthly_reports_student_project_period",
        "monthly_reports",
        ["student_id", "project_id", "year", "month"],
    )
    op.create_foreign_key(
        "fk_monthly_reports_project_id",
        "monthly_reports",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.add_column(
        "students",
        sa.Column(
            "is_first_login",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("students", "is_first_login")
    # FK nomi bazada ikki xil bo'lishi mumkin (avtomatik yoki nomli), ikkalasini ham xavfsiz o'chiramiz
    op.execute(
        "ALTER TABLE monthly_reports DROP CONSTRAINT IF EXISTS monthly_reports_project_id_fkey"
    )
    op.execute(
        "ALTER TABLE monthly_reports DROP CONSTRAINT IF EXISTS fk_monthly_reports_project_id"
    )
    op.drop_constraint(
        "uq_monthly_reports_student_project_period", "monthly_reports", type_="unique"
    )
    op.drop_index(op.f("ix_monthly_reports_project_id"), table_name="monthly_reports")
    op.create_unique_constraint(
        "uq_monthly_reports_student_period_title",
        "monthly_reports",
        ["student_id", "year", "month", "title"],
    )
    op.drop_column("monthly_reports", "project_id")
