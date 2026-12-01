"""Stage 7 unified intelligence data model, observations, and provenance migrations

Revision ID: p400_08
Revises: p400_07
Create Date: 2026-11-16 20:30:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.engine.reflection import Inspector


# revision identifiers, used by Alembic.
revision: str = "p400_08"
down_revision: Union[str, Sequence[str], None] = "p400_07"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = set(inspector.get_table_names())

    # 1. unified_observations
    if "unified_observations" not in existing_tables:
        op.create_table(
            "unified_observations",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("project_id", sa.String(length=64), nullable=False),
            sa.Column("asset_id", sa.String(length=64), nullable=False),
            sa.Column("canonical_id", sa.String(length=512), nullable=False),
            sa.Column("observation_type", sa.String(length=64), nullable=False),
            sa.Column("observed_value", sa.String(length=2048), nullable=False),
            sa.Column("attributes_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("source_tool_id", sa.String(length=64), nullable=False),
            sa.Column("source_tool_version", sa.String(length=64), nullable=True),
            sa.Column("source_adapter_id", sa.String(length=64), nullable=True),
            sa.Column("execution_id", sa.String(length=64), nullable=True),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="CONFIRMED"),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("evidence_ref", sa.String(length=255), nullable=True),
            sa.Column("first_observed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_unified_obs_project_id", "unified_observations", ["project_id"], unique=False)
        op.create_index("ix_unified_obs_asset_id", "unified_observations", ["asset_id"], unique=False)
        op.create_index("ix_unified_obs_canonical_id", "unified_observations", ["canonical_id"], unique=False)
        op.create_index("ix_unified_obs_obs_type", "unified_observations", ["observation_type"], unique=False)
        op.create_index("ix_unified_obs_source_tool", "unified_observations", ["source_tool_id"], unique=False)
        op.create_index("ix_unified_obs_execution_id", "unified_observations", ["execution_id"], unique=False)

    # 2. unified_provenances
    if "unified_provenances" not in existing_tables:
        op.create_table(
            "unified_provenances",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("project_id", sa.String(length=64), nullable=False),
            sa.Column("observation_id", sa.String(length=64), nullable=True),
            sa.Column("asset_id", sa.String(length=64), nullable=True),
            sa.Column("source_tool", sa.String(length=64), nullable=False),
            sa.Column("source_tool_version", sa.String(length=64), nullable=True),
            sa.Column("adapter_version", sa.String(length=64), nullable=True),
            sa.Column("execution_id", sa.String(length=64), nullable=True),
            sa.Column("collection_method", sa.String(length=64), nullable=False, server_default="DIRECT_ADAPTER_EXECUTION"),
            sa.Column("target_scope", sa.String(length=255), nullable=False, server_default="IN_SCOPE"),
            sa.Column("parameter_fingerprint", sa.String(length=64), nullable=True),
            sa.Column("raw_evidence_path", sa.Text(), nullable=True),
            sa.Column("raw_evidence_sha256", sa.String(length=64), nullable=True),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_unified_prov_project_id", "unified_provenances", ["project_id"], unique=False)
        op.create_index("ix_unified_prov_obs_id", "unified_provenances", ["observation_id"], unique=False)
        op.create_index("ix_unified_prov_asset_id", "unified_provenances", ["asset_id"], unique=False)
        op.create_index("ix_unified_prov_source_tool", "unified_provenances", ["source_tool"], unique=False)
        op.create_index("ix_unified_prov_execution_id", "unified_provenances", ["execution_id"], unique=False)
        op.create_index("ix_unified_prov_param_fp", "unified_provenances", ["parameter_fingerprint"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = set(inspector.get_table_names())

    if "unified_provenances" in existing_tables:
        op.drop_table("unified_provenances")
    if "unified_observations" in existing_tables:
        op.drop_table("unified_observations")
