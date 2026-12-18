"""Store explicit NeuroMatch relevance feedback."""
import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"


def upgrade():
    op.create_table(
        "neuromatch_feedback",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("candidate_id", sa.Uuid(), sa.ForeignKey("profiles.user_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("feedback", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("feedback IN ('relevant', 'not_relevant')", name="valid_neuromatch_feedback"),
    )
    op.create_index("ix_neuromatch_feedback_candidate_id", "neuromatch_feedback", ["candidate_id"])


def downgrade():
    op.drop_index("ix_neuromatch_feedback_candidate_id", table_name="neuromatch_feedback")
    op.drop_table("neuromatch_feedback")
