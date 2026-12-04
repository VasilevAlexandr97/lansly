"""Add trial notifications table.

Revision ID: e46f128f53b4
Revises: 5d5aca1e5e0c
"""

import sqlalchemy as sa

from alembic import op

revision = "e46f128f53b4"
down_revision = "5d5aca1e5e0c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "trial_notifications",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_trial_notifications_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "user_id", "kind", name=op.f("pk_trial_notifications"),
        ),
    )


def downgrade() -> None:
    op.drop_table("trial_notifications")
