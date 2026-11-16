"""phase_2_discovery_engine

Revision ID: b2c3d4e5f6a8
Revises: a1b2c3d4e5f7
Create Date: 2026-09-05 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b2c3d4e5f6a8"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. Create discoveries table
    if "discoveries" not in tables:
        op.create_table(
            "discoveries",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "target_id",
                sa.String(length=36),
                sa.ForeignKey("targets.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("profile", sa.String(length=32), nullable=False, server_default="BASIC"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="CREATED"),
            sa.Column("dry_run", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("summary_json", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_discoveries_project_id", "discoveries", ["project_id"], unique=False)
        op.create_index("ix_discoveries_target_id", "discoveries", ["target_id"], unique=False)
        op.create_index("ix_discoveries_profile", "discoveries", ["profile"], unique=False)
        op.create_index("ix_discoveries_status", "discoveries", ["status"], unique=False)

    # 2. Create discovery_tasks table
    if "discovery_tasks" not in tables:
        op.create_table(
            "discovery_tasks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "discovery_id",
                sa.String(length=36),
                sa.ForeignKey("discoveries.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("provider_name", sa.String(length=64), nullable=False),
            sa.Column("stage", sa.String(length=32), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="QUEUED"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("raw_output_ref", sa.String(length=512), nullable=True),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("stats_json", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index(
            "ix_discovery_tasks_discovery_id", "discovery_tasks", ["discovery_id"], unique=False
        )
        op.create_index(
            "ix_discovery_tasks_provider_name", "discovery_tasks", ["provider_name"], unique=False
        )
        op.create_index("ix_discovery_tasks_stage", "discovery_tasks", ["stage"], unique=False)
        op.create_index("ix_discovery_tasks_status", "discovery_tasks", ["status"], unique=False)

    # 3. Create discovery_observations table
    if "discovery_observations" not in tables:
        op.create_table(
            "discovery_observations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "discovery_id",
                sa.String(length=36),
                sa.ForeignKey("discoveries.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "task_id",
                sa.String(length=36),
                sa.ForeignKey("discovery_tasks.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column(
                "asset_id",
                sa.String(length=36),
                sa.ForeignKey("assets.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("observation_type", sa.String(length=64), nullable=False),
            sa.Column("raw_data_json", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index(
            "ix_discovery_observations_discovery_id",
            "discovery_observations",
            ["discovery_id"],
            unique=False,
        )
        op.create_index(
            "ix_discovery_observations_type",
            "discovery_observations",
            ["observation_type"],
            unique=False,
        )

    # 4. Create discovery_events table
    if "discovery_events" not in tables:
        op.create_table(
            "discovery_events",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "discovery_id",
                sa.String(length=36),
                sa.ForeignKey("discoveries.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("event_type", sa.String(length=64), nullable=False),
            sa.Column("payload_json", sa.Text(), nullable=False),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index(
            "ix_discovery_events_discovery_id",
            "discovery_events",
            ["discovery_id"],
            unique=False,
        )
        op.create_index(
            "ix_discovery_events_event_type",
            "discovery_events",
            ["event_type"],
            unique=False,
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    if "discovery_events" in tables:
        op.drop_table("discovery_events")
    if "discovery_observations" in tables:
        op.drop_table("discovery_observations")
    if "discovery_tasks" in tables:
        op.drop_table("discovery_tasks")
    if "discoveries" in tables:
        op.drop_table("discoveries")
