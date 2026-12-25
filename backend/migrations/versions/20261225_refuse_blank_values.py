"""refuse blank values"""

from alembic import op

revision = "3b1f0c9a72de"
down_revision = "fd46ede78738"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_check_constraint(op.f("ck_field_values_not_blank"), "field_values", "value <> ''")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_field_values_not_blank"), "field_values", type_="check")
