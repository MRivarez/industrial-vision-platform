"""add image display name

Revision ID: e42d93ab1c40
Revises: d1ecb5e61050
Create Date: 2026-07-24 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "e42d93ab1c40"
down_revision = "d1ecb5e61050"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("image_records", sa.Column("display_name", sa.String(length=180), nullable=True))
    op.create_index("ix_image_records_display_name", "image_records", ["display_name"], unique=False)
    op.execute("UPDATE image_records SET display_name = batch_number WHERE display_name IS NULL")


def downgrade() -> None:
    op.drop_index("ix_image_records_display_name", table_name="image_records")
    op.drop_column("image_records", "display_name")
