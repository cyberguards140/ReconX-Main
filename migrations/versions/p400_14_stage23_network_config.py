"""Stage 23 Network Config tables

Revision ID: p400_14
Revises: p400_13
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_14"
down_revision: Union[str, Sequence[str], None] = "p400_13"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "network_config_profiles" not in existing:
        op.create_table(
            "network_config_profiles",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("name", sa.String(length=128), nullable=False),
            sa.Column("domain", sa.String(length=64), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=''),
            sa.Column("version", sa.String(length=32), nullable=False, server_default='1.0.0'),
            sa.Column("is_builtin", sa.Boolean(), nullable=False, server_default='1'),
            sa.Column("limits_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("tool_configurations_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("workflow_steps_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_net_prof_domain", "network_config_profiles", ['domain'], unique=False)
        op.create_index("ix_net_prof_builtin", "network_config_profiles", ['is_builtin'], unique=False)
    if "network_workflow_plans" not in existing:
        op.create_table(
            "network_workflow_plans",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("profile_id", sa.String(length=64), nullable=False),
            sa.Column("stages_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("steps_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("dry_run_commands_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("limits_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("estimated_duration", sa.Integer(), nullable=False, server_default='60'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_net_plan_target", "network_workflow_plans", ['target'], unique=False)
        op.create_index("ix_net_plan_profile", "network_workflow_plans", ['profile_id'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "network_workflow_plans" in existing:
        op.drop_table("network_workflow_plans")
    if "network_config_profiles" in existing:
        op.drop_table("network_config_profiles")
