"""phase_1_target_scope_assets

Revision ID: a1b2c3d4e5f7
Revises: f5b2c3d4e5f6
Create Date: 2026-09-05 10:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f7"
down_revision: Union[str, Sequence[str], None] = "f5b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. Create scope_rules table if not exists
    if "scope_rules" not in tables:
        op.create_table(
            "scope_rules",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("rule_type", sa.String(length=20), nullable=False),
            sa.Column("pattern", sa.String(length=2048), nullable=False),
            sa.Column("normalized_pattern", sa.String(length=2048), nullable=False),
            sa.Column("resource_type", sa.String(length=50), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_scope_rules_project_id", "scope_rules", ["project_id"], unique=False)
        op.create_index("ix_scope_rules_rule_type", "scope_rules", ["rule_type"], unique=False)
        op.create_index("ix_scope_rules_is_active", "scope_rules", ["is_active"], unique=False)
        op.create_index(
            "ix_scope_rules_normalized_pattern",
            "scope_rules",
            ["normalized_pattern"],
            unique=False,
        )

    # 2. Update projects table
    if "projects" in tables:
        columns = [c["name"] for c in inspector.get_columns("projects")]
        if "slug" not in columns:
            op.add_column("projects", sa.Column("slug", sa.String(length=120), nullable=True))
            op.create_index("ix_projects_slug", "projects", ["slug"], unique=False)

    # 3. Update assets table
    if "assets" in tables:
        columns = [c["name"] for c in inspector.get_columns("assets")]
        if "normalized_value" not in columns:
            op.add_column(
                "assets",
                sa.Column("normalized_value", sa.String(length=2048), nullable=True, server_default=""),
            )
            op.create_index("ix_assets_normalized_value", "assets", ["normalized_value"], unique=False)
        if "scope_status" not in columns:
            op.add_column(
                "assets",
                sa.Column("scope_status", sa.String(length=20), nullable=False, server_default="UNKNOWN"),
            )
            op.create_index("ix_assets_scope_status", "assets", ["scope_status"], unique=False)
        if "scope_reason" not in columns:
            op.add_column("assets", sa.Column("scope_reason", sa.Text(), nullable=True))
        if "scope_rule_id" not in columns:
            op.add_column("assets", sa.Column("scope_rule_id", sa.String(length=36), nullable=True))
            op.create_index("ix_assets_scope_rule_id", "assets", ["scope_rule_id"], unique=False)
        if "status" not in columns:
            op.add_column(
                "assets",
                sa.Column("status", sa.String(length=30), nullable=False, server_default="DISCOVERED"),
            )
            op.create_index("ix_assets_status", "assets", ["status"], unique=False)
        if "confidence" not in columns:
            op.add_column(
                "assets",
                sa.Column("confidence", sa.String(length=20), nullable=False, server_default="UNKNOWN"),
            )
            op.create_index("ix_assets_confidence", "assets", ["confidence"], unique=False)
        if "source_type" not in columns:
            op.add_column(
                "assets",
                sa.Column("source_type", sa.String(length=30), nullable=False, server_default="MANUAL"),
            )
            op.create_index("ix_assets_source_type", "assets", ["source_type"], unique=False)
        if "source_reference" not in columns:
            op.add_column("assets", sa.Column("source_reference", sa.String(length=255), nullable=True))
        if "first_seen" not in columns:
            op.add_column("assets", sa.Column("first_seen", sa.DateTime(timezone=True), nullable=True))
        if "last_seen" not in columns:
            op.add_column("assets", sa.Column("last_seen", sa.DateTime(timezone=True), nullable=True))
        if "metadata_json" not in columns:
            op.add_column("assets", sa.Column("metadata_json", sa.Text(), nullable=True))

        # Data backfills for existing rows
        op.execute(
            "UPDATE assets SET normalized_value = lower(value) WHERE normalized_value IS NULL OR normalized_value = ''"
        )
        op.execute("UPDATE assets SET first_seen = created_at WHERE first_seen IS NULL")
        op.execute("UPDATE assets SET last_seen = updated_at WHERE last_seen IS NULL")


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    if "assets" in tables:
        columns = [c["name"] for c in inspector.get_columns("assets")]
        for col in [
            "metadata_json",
            "last_seen",
            "first_seen",
            "source_reference",
            "source_type",
            "confidence",
            "status",
            "scope_rule_id",
            "scope_reason",
            "scope_status",
            "normalized_value",
        ]:
            if col in columns:
                try:
                    op.drop_column("assets", col)
                except Exception:
                    pass

    if "projects" in tables:
        columns = [c["name"] for c in inspector.get_columns("projects")]
        if "slug" in columns:
            try:
                op.drop_index("ix_projects_slug", table_name="projects")
                op.drop_column("projects", "slug")
            except Exception:
                pass

    if "scope_rules" in tables:
        op.drop_table("scope_rules")
